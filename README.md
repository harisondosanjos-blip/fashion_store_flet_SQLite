# Fashion Store — Loja Virtual com Flet e SQLite

Projeto acadêmico de uma loja virtual de roupas desenvolvido em Python com Flet e SQLite. Esta revisão mantém as seis telas e a identidade visual da versão original.

## Funcionalidades
- Painel com indicadores de produtos, estoque, pedidos e vendas.
- Catálogo de produtos com pesquisa.
- CRUD de produtos (cadastrar, consultar, editar e excluir).
- Carrinho com alteração de quantidades e cálculo automático.
- Finalização de pedidos com validação de preços e estoque e baixa automática.
- Histórico de pedidos e itens vendidos, mesmo após excluir produtos.
- Cadastro e consulta de clientes.
- Persistência local em SQLite.

## Requisitos
- Python 3.10 ou superior (recomendado 3.12).
- Flet 0.80.5, com o cliente desktop, definido em `requirements.txt`.
- Internet para a instalação inicial das dependências.

## Como executar no Windows

Extraia todo o ZIP. Abra a pasta `Fashion_Store_Flet_SQLite` no VS Code ou no terminal PowerShell e execute:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Se o comando `py` não estiver disponível, substitua `py -3` por `python`. Os comandos usam diretamente o Python do ambiente virtual, sem depender de `Activate.ps1` ou de mudanças na política de execução do Windows.

Alternativamente, abra `scripts/executar_windows.bat`, que cria o ambiente virtual, instala as dependências e inicia o programa.

## Banco de dados

O arquivo `loja_virtual.db` será criado automaticamente na pasta do projeto na primeira execução, com seis produtos de demonstração. Depois disso, as alterações são preservadas; excluir todos os produtos não os restaura ao reabrir a aplicação. Se estiver substituindo uma instalação existente, faça uma cópia de segurança do seu banco antes de mover o arquivo para a nova pasta.

## Testes

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Os testes usam bancos temporários e não alteram o banco da loja. Também podem ser executados com `python -m unittest discover -s tests -v`, sem instalar Flet.

## Estrutura

```text
Fashion_Store_Flet_SQLite/
├── main.py                 # Interface e eventos Flet
├── banco.py                # SQLite e regras de finalização
├── requirements.txt        # Dependências fixadas
├── README.md               # Instruções de uso
├── CORRECOES.md             # Alterações e validação
├── .gitignore
├── scripts/
│   ├── executar_windows.bat
│   └── testar_windows.bat
└── tests/
    └── test_banco.py
```

## Observações

Protótipo acadêmico local. Não processa pagamentos reais. O carrinho permanece em memória até a compra ou o encerramento da sessão. Os pedidos guardam o nome informado pelo operador, como no projeto original. Para publicação comercial, implemente autenticação, privacidade, backups e integração segura de pagamentos.

## Referências
- Flet: https://flet.dev/docs/
- Migração de APIs: https://flet.dev/docs/updates/migrate-to-1-0/
- NavigationRail: https://flet.dev/docs/controls/navigationrail/
- SnackBar: https://flet.dev/docs/controls/snackbar/
- SQLite: https://www.sqlite.org/docs.html
