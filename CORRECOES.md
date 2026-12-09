# Relatório de revisão

## Correções
- Fixação da versão do Flet e inclusão do cliente desktop.
- Adequação das APIs de bordas, padding, dropdown, botões, janela e notificações.
- NavigationRail estendido com label_type NONE e altura delimitada; sincronização da seção selecionada com atalhos da loja e finalização de pedidos.
- Remoção do scroll da página raiz para evitar conflitos com controles expandidos; scroll no conteúdo e nas tabelas.
- Validação de preço finito e com até duas casas decimais, estoque inteiro e campos obrigatórios.
- Reconsulta do estoque ao adicionar itens e conferência de valores e quantidades na finalização.
- Uso de Decimal nos cálculos monetários, mantendo o esquema SQLite original.
- Transação única com BEGIN IMMEDIATE para pedido, itens e baixa de estoque; rollback automático em caso de falha.
- Remoção de produtos excluídos do carrinho; preservação do nome do cliente quando as quantidades mudam.
- Inicialização única dos produtos de exemplo e fechamento das conexões SQLite.
- Scripts Windows sem exigir a ativação do ambiente virtual.

## Validação executada
- Compilação de main.py e banco.py: aprovada.
- 12 testes automatizados de SQLite: aprovados (CRUD, clientes, inicialização, exclusão persistente, pedidos, estoque, validação, alteração de preço, produto excluído, rollback e concorrência).

## Limitação
O ambiente de revisão não tinha Flet instalado e o acesso à rede para instalação via pip falhou. A interface foi revisada estaticamente com apoio da documentação oficial; sua execução gráfica e os scripts Windows ainda precisam ser confirmados no computador de destino. Não se afirma que esses testes gráficos foram executados.
