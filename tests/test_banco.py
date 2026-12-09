import sqlite3
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import banco


class BancoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.original = banco.DB_PATH
        banco.DB_PATH = Path(self.tmp.name) / 'teste.db'
        banco.iniciar_banco()
        self.produto = banco.consultar('SELECT * FROM produtos ORDER BY id')[0]
        self.pid = self.produto['id']

    def tearDown(self):
        banco.DB_PATH = self.original
        self.tmp.cleanup()

    def estoque(self):
        return banco.consultar('SELECT estoque FROM produtos WHERE id=?', (self.pid,))[0][0]

    def test_inicializacao_sem_duplicar(self):
        banco.iniciar_banco()
        self.assertEqual(len(banco.consultar('SELECT * FROM produtos')), 6)

    def test_exclusao_total_persiste(self):
        banco.executar('DELETE FROM produtos')
        banco.iniciar_banco()
        self.assertEqual(banco.consultar('SELECT * FROM produtos'), [])

    def test_crud_produto(self):
        pid = banco.executar('INSERT INTO produtos(nome,categoria,preco,estoque) VALUES(?,?,?,?)', ('Teste','Outros',10.25,2))
        banco.executar('UPDATE produtos SET preco=?,estoque=? WHERE id=?', (12.50,3,pid))
        p = banco.consultar('SELECT * FROM produtos WHERE id=?', (pid,))[0]
        self.assertEqual((p['preco'],p['estoque']), (12.50,3))
        banco.executar('DELETE FROM produtos WHERE id=?', (pid,))
        self.assertFalse(banco.consultar('SELECT * FROM produtos WHERE id=?', (pid,)))

    def test_cliente(self):
        cid = banco.executar('INSERT INTO clientes(nome,telefone,endereco) VALUES(?,?,?)', ('Ana','123','Rua A'))
        self.assertEqual(banco.consultar('SELECT nome FROM clientes WHERE id=?', (cid,))[0][0], 'Ana')

    def test_pedido_e_baixa(self):
        anterior = self.estoque()
        pedido = banco.registrar_pedido('Ana', {self.pid: 3})
        self.assertEqual(self.estoque(), anterior-3)
        p = banco.consultar('SELECT * FROM pedidos WHERE id=?', (pedido,))[0]
        self.assertEqual(Decimal(str(p['total'])), Decimal('149.70'))
        item = banco.consultar('SELECT * FROM itens_pedido WHERE pedido_id=?', (pedido,))[0]
        self.assertEqual(item['quantidade'],3)
        banco.executar('DELETE FROM produtos WHERE id=?', (self.pid,))
        self.assertEqual(banco.consultar('SELECT produto_nome FROM itens_pedido WHERE pedido_id=?', (pedido,))[0][0], self.produto['nome'])

    def test_estoque_insuficiente_sem_alteracoes(self):
        anterior = self.estoque()
        with self.assertRaises(ValueError):
            banco.registrar_pedido('Ana', {self.pid: anterior+1})
        self.assertEqual(self.estoque(), anterior)
        self.assertFalse(banco.consultar('SELECT * FROM pedidos'))

    def test_produto_excluido(self):
        banco.executar('DELETE FROM produtos WHERE id=?', (self.pid,))
        with self.assertRaises(ValueError):
            banco.registrar_pedido('Ana', {self.pid:1})
        self.assertFalse(banco.consultar('SELECT * FROM pedidos'))

    def test_preco_alterado(self):
        with self.assertRaises(ValueError):
            banco.registrar_pedido('Ana', {self.pid:1}, {self.pid:Decimal('1.00')})
        self.assertFalse(banco.consultar('SELECT * FROM pedidos'))

    def test_dados_invalidos(self):
        for cliente, carrinho in [('',{self.pid:1}),('Ana',{}),('Ana',{self.pid:0}),('Ana',{self.pid:-1}),('Ana',{self.pid:1.5})]:
            with self.subTest(cliente=cliente,carrinho=carrinho), self.assertRaises(ValueError):
                banco.registrar_pedido(cliente,carrinho)
        self.assertFalse(banco.consultar('SELECT * FROM pedidos'))

    def test_validar_preco(self):
        self.assertEqual(banco.validar_preco('49,90'),49.90)
        self.assertEqual(banco.validar_preco('0'),0)
        for invalido in ('','NaN','Infinity','-1','1.234','1e100','abc'):
            with self.subTest(preco=invalido), self.assertRaises(ValueError):
                banco.validar_preco(invalido)

    def test_rollback_falha_durante_gravacao(self):
        anterior = self.estoque()
        banco.executar("CREATE TRIGGER falha BEFORE UPDATE ON produtos BEGIN SELECT RAISE(ABORT, 'falha'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            banco.registrar_pedido('Ana',{self.pid:1})
        self.assertFalse(banco.consultar('SELECT * FROM pedidos'))
        self.assertFalse(banco.consultar('SELECT * FROM itens_pedido'))
        self.assertEqual(self.estoque(),anterior)

    def test_vendas_concorrentes(self):
        banco.executar('UPDATE produtos SET estoque=1 WHERE id=?',(self.pid,))
        def comprar():
            try:
                banco.registrar_pedido('Ana',{self.pid:1})
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(max_workers=2) as executor:
            resultados=list(executor.map(lambda _:comprar(),range(2)))
        self.assertEqual(sum(resultados),1)
        self.assertEqual(self.estoque(),0)
        self.assertEqual(len(banco.consultar('SELECT * FROM pedidos')),1)


if __name__ == '__main__':
    unittest.main()
