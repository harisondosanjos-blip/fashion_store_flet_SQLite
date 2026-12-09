import sqlite3
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager, closing
from decimal import Decimal, InvalidOperation

DB_PATH = Path(__file__).with_name("loja_virtual.db")


@contextmanager
def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    with closing(conn), conn:
        yield conn


def iniciar_banco():
    with conectar() as db:
        db.execute("BEGIN IMMEDIATE")
        existente = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='produtos'").fetchone()
        schema = """
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            categoria TEXT NOT NULL,
            preco REAL NOT NULL CHECK(preco >= 0),
            estoque INTEGER NOT NULL DEFAULT 0 CHECK(estoque >= 0),
            descricao TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            telefone TEXT DEFAULT '',
            endereco TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente TEXT NOT NULL,
            data TEXT NOT NULL,
            total REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS itens_pedido (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id INTEGER NOT NULL REFERENCES pedidos(id),
            produto_id INTEGER,
            produto_nome TEXT NOT NULL,
            quantidade INTEGER NOT NULL,
            preco_unitario REAL NOT NULL
        );
        """
        for instrucao in schema.split(";"):
            if instrucao.strip():
                db.execute(instrucao)
        db.execute("CREATE TABLE IF NOT EXISTS configuracao (chave TEXT PRIMARY KEY)")
        inicializado = db.execute("SELECT 1 FROM configuracao WHERE chave='inicializado'").fetchone()
        # Preserve an existing database, including one with all products deleted.
        if not inicializado and not existente:
            exemplos = [
                ("Camiseta básica", "Camisetas", 49.90, 20, "Camiseta confortável de algodão."),
                ("Calça jeans", "Calças", 129.90, 12, "Calça jeans de corte tradicional."),
                ("Vestido casual", "Vestidos", 159.90, 8, "Vestido leve para o dia a dia."),
                ("Tênis urbano", "Calçados", 219.90, 10, "Tênis casual para uso diário."),
                ("Bolsa transversal", "Acessórios", 89.90, 15, "Bolsa prática e versátil."),
                ("Moletom", "Casacos", 139.90, 7, "Moletom confortável.")
            ]
            db.executemany(
                "INSERT INTO produtos(nome,categoria,preco,estoque,descricao) VALUES(?,?,?,?,?)",
                exemplos
            )

        db.execute("INSERT OR IGNORE INTO configuracao(chave) VALUES('inicializado')")


def consultar(sql, params=()):
    with conectar() as db:
        return db.execute(sql, params).fetchall()


def executar(sql, params=()):
    with conectar() as db:
        return db.execute(sql, params).lastrowid


def validar_preco(texto):
    try:
        valor = Decimal((texto or "").strip().replace(",", "."))
        if not valor.is_finite() or valor < 0 or valor > Decimal("999999999.99"):
            raise ValueError
        if valor != valor.quantize(Decimal("0.01")):
            raise ValueError
        return float(valor)
    except (InvalidOperation, ValueError):
        raise ValueError("Informe um preço válido, com até duas casas decimais.") from None


def valor_decimal(valor):
    return Decimal(str(valor)).quantize(Decimal("0.01"))


def registrar_pedido(cliente, carrinho, precos_exibidos=None):
    """Grava pedido, itens e estoque em uma única transação SQLite."""
    cliente = (cliente or "").strip()
    if not cliente:
        raise ValueError("Informe o nome do cliente.")
    if not carrinho:
        raise ValueError("O carrinho está vazio.")
    with conectar() as db:
        db.execute("BEGIN IMMEDIATE")
        itens = []
        total = Decimal("0.00")
        for pid, qtd in carrinho.items():
            if type(qtd) is not int or qtd <= 0:
                raise ValueError("Quantidade inválida no carrinho.")
            p = db.execute("SELECT * FROM produtos WHERE id=?", (pid,)).fetchone()
            if p is None:
                raise ValueError("Um produto foi excluído. Revise o carrinho.")
            if p["estoque"] < qtd:
                raise ValueError(f"Estoque insuficiente para {p['nome']}.")
            preco = valor_decimal(p["preco"])
            if precos_exibidos is not None and precos_exibidos.get(pid) != preco:
                raise ValueError("O preço de um produto mudou. Confira o novo total.")
            total += preco * qtd
            itens.append((p, qtd, preco))
        pedido_id = db.execute(
            "INSERT INTO pedidos(cliente,data,total) VALUES(?,?,?)",
            (cliente, datetime.now().strftime("%d/%m/%Y %H:%M"), float(total)),
        ).lastrowid
        for p, qtd, preco in itens:
            db.execute(
                "INSERT INTO itens_pedido(pedido_id,produto_id,produto_nome,quantidade,preco_unitario) VALUES(?,?,?,?,?)",
                (pedido_id, p["id"], p["nome"], qtd, float(preco)),
            )
            cur = db.execute("UPDATE produtos SET estoque=estoque-? WHERE id=? AND estoque>=?", (qtd, p["id"], qtd))
            if cur.rowcount != 1:
                raise ValueError("Estoque alterado. Revise o carrinho.")
        return pedido_id
