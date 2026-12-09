import sqlite3
from decimal import Decimal
import flet as ft
from banco import iniciar_banco, consultar, executar, validar_preco, valor_decimal, registrar_pedido


def moeda(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main(page: ft.Page):
    iniciar_banco()
    page.title = "Fashion Store | Loja Virtual"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.PINK)
    page.padding = 0
    page.window.width = 1180
    page.window.height = 780
    page.window.min_width = 850
    page.window.min_height = 540
    page.bgcolor = ft.Colors.GREY_50

    carrinho = {}
    nome_cliente = "Cliente balcão"
    conteudo = ft.Container(expand=True, padding=24)
    titulo_pagina = ft.Text("Visão geral", size=25, weight=ft.FontWeight.BOLD)

    def aviso(msg, erro=False):
        page.show_dialog(ft.SnackBar(
            content=ft.Text(msg, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_700 if erro else ft.Colors.GREEN_700,
        ))

    def card_resumo(rotulo, valor, icone, cor):
        return ft.Container(
            expand=True, padding=18, bgcolor=ft.Colors.WHITE,
            border_radius=14, border=ft.Border.all(1, ft.Colors.GREY_200),
            content=ft.Row([
                ft.Container(width=46, height=46, border_radius=12,
                             bgcolor=cor, alignment=ft.Alignment.CENTER,
                             content=ft.Icon(icone, color=ft.Colors.WHITE, size=24)),
                ft.Column([ft.Text(rotulo, color=ft.Colors.GREY_700, size=12),
                           ft.Text(str(valor), size=21, weight=ft.FontWeight.BOLD)],
                          spacing=4)
            ])
        )

    def mostrar_dashboard():
        produtos = consultar("SELECT COUNT(*) n FROM produtos")[0]["n"]
        estoque = consultar("SELECT COALESCE(SUM(estoque),0) n FROM produtos")[0]["n"]
        pedidos = consultar("SELECT COUNT(*) n FROM pedidos")[0]["n"]
        vendas = consultar("SELECT COALESCE(SUM(total),0) n FROM pedidos")[0]["n"]
        recentes = consultar("SELECT id,cliente,data,total FROM pedidos ORDER BY id DESC LIMIT 5")
        conteudo.content = ft.Column([
            ft.Text("Bem-vindo à Fashion Store", size=23, weight=ft.FontWeight.BOLD),
            ft.Text("Painel de controle da sua loja virtual.", color=ft.Colors.GREY_700),
            ft.Row([
                card_resumo("Produtos cadastrados", produtos, ft.Icons.INVENTORY_2, ft.Colors.PINK_400),
                card_resumo("Unidades em estoque", estoque, ft.Icons.WAREHOUSE, ft.Colors.BLUE_400),
            ]),
            ft.Row([
                card_resumo("Pedidos realizados", pedidos, ft.Icons.SHOPPING_BAG, ft.Colors.ORANGE_400),
                card_resumo("Total em vendas", moeda(vendas), ft.Icons.PAYMENTS, ft.Colors.GREEN_500),
            ]),
            ft.Text("Pedidos recentes", size=18, weight=ft.FontWeight.BOLD),
            ft.Row([ft.DataTable(
                columns=[ft.DataColumn(ft.Text("Pedido")), ft.DataColumn(ft.Text("Cliente")),
                         ft.DataColumn(ft.Text("Data")), ft.DataColumn(ft.Text("Total"))],
                rows=[ft.DataRow(cells=[
                    ft.DataCell(ft.Text(f"#{r['id']}")), ft.DataCell(ft.Text(r["cliente"])),
                    ft.DataCell(ft.Text(r["data"])), ft.DataCell(ft.Text(moeda(r["total"])))
                ]) for r in recentes]
            )], scroll=ft.ScrollMode.AUTO) if recentes else ft.Text("Ainda não existem pedidos.")
        ], spacing=18, scroll=ft.ScrollMode.AUTO)
        page.update()

    def abrir_form_produto(produto=None):
        nome = ft.TextField(label="Nome do produto", value=produto["nome"] if produto else "")
        categoria = ft.Dropdown(label="Categoria", value=produto["categoria"] if produto else "Camisetas",
            options=[ft.DropdownOption(key=x, text=x) for x in ["Camisetas","Calças","Vestidos","Calçados","Casacos","Acessórios","Outros"]])
        preco = ft.TextField(label="Preço (ex.: 59.90)", value=str(produto["preco"]) if produto else "", keyboard_type=ft.KeyboardType.NUMBER)
        estoque = ft.TextField(label="Quantidade em estoque", value=str(produto["estoque"]) if produto else "0", keyboard_type=ft.KeyboardType.NUMBER)
        descricao = ft.TextField(label="Descrição", value=produto["descricao"] if produto else "", multiline=True, min_lines=2)
        erro_form = ft.Text("", color=ft.Colors.RED_700)
        def salvar(e):
            try:
                p = validar_preco(preco.value)
                q = int(estoque.value or "")
                if not (nome.value or "").strip() or p < 0 or not 0 <= q <= 2147483647:
                    raise ValueError
                dados = (nome.value.strip(), categoria.value or "Outros", p, q, descricao.value or "")
                if produto:
                    executar("UPDATE produtos SET nome=?,categoria=?,preco=?,estoque=?,descricao=? WHERE id=?",
                             dados + (produto["id"],))
                else:
                    executar("INSERT INTO produtos(nome,categoria,preco,estoque,descricao) VALUES(?,?,?,?,?)", dados)
                page.pop_dialog()
                mostrar_produtos()
                aviso("Produto salvo com sucesso!")
            except (ValueError, TypeError, OverflowError):
                erro_form.value = "Confira o nome, preço e quantidade informados."
                page.update()
            except sqlite3.Error:
                erro_form.value = "Não foi possível salvar. Tente novamente."
                page.update()
        page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text("Editar produto" if produto else "Novo produto"),
            content=ft.Column([nome,categoria,preco,estoque,descricao,erro_form], tight=True, width=390, scroll=ft.ScrollMode.AUTO),
            actions=[ft.TextButton(content="Cancelar", on_click=lambda e: page.pop_dialog()),
                     ft.FilledButton(content="Salvar", on_click=salvar)]
        ))

    def mostrar_produtos(filtro=""):
        linhas = consultar("SELECT * FROM produtos WHERE nome LIKE ? OR categoria LIKE ? ORDER BY nome",
                           (f"%{filtro}%", f"%{filtro}%"))
        busca = ft.TextField(label="Pesquisar produto ou categoria", prefix_icon=ft.Icons.SEARCH,
                             value=filtro, expand=True)
        tabela = ft.Column(spacing=8)
        def atualizar(e):
            mostrar_produtos(busca.value or "")
        busca.on_submit = atualizar
        for p in linhas:
            tabela.controls.append(ft.Container(
                padding=12, border=ft.Border.all(1, ft.Colors.GREY_200), border_radius=10,
                content=ft.Row([
                    ft.Column([ft.Text(p["nome"], weight=ft.FontWeight.BOLD),
                               ft.Text(f"{p['categoria']} • Estoque: {p['estoque']}", size=12, color=ft.Colors.GREY_700)], expand=True, spacing=3),
                    ft.Text(moeda(p["preco"]), weight=ft.FontWeight.BOLD),
                    ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Editar",
                                  on_click=lambda e, item=dict(p): abrir_form_produto(item)),
                    ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Excluir",
                                  on_click=lambda e, pid=p["id"]: confirmar_exclusao(pid))
                ], vertical_alignment=ft.CrossAxisAlignment.CENTER)
            ))
        conteudo.content = ft.Column([
            ft.Row([ft.Text("Produtos", size=23, weight=ft.FontWeight.BOLD), ft.Container(expand=True),
                    ft.FilledButton(content="Adicionar produto", icon=ft.Icons.ADD, on_click=lambda e: abrir_form_produto())]),
            ft.Row([busca, ft.OutlinedButton(content="Pesquisar", icon=ft.Icons.SEARCH, on_click=atualizar)]),
            ft.Text(f"{len(linhas)} produto(s) encontrado(s).", color=ft.Colors.GREY_700),
            tabela if linhas else ft.Text("Nenhum produto encontrado.")
        ], spacing=14, scroll=ft.ScrollMode.AUTO)
        page.update()

    def confirmar_exclusao(pid):
        def excluir(e):
            try:
                executar("DELETE FROM produtos WHERE id=?", (pid,))
            except sqlite3.Error:
                page.pop_dialog()
                aviso("Não foi possível excluir o produto.", True)
                return
            carrinho.pop(pid, None)
            page.pop_dialog()
            mostrar_produtos()
            aviso("Produto excluído.")
        page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text("Excluir produto?"),
            content=ft.Text("Essa operação não poderá ser desfeita."),
            actions=[ft.TextButton(content="Cancelar", on_click=lambda e: page.pop_dialog()),
                     ft.FilledButton(content="Excluir", on_click=excluir, bgcolor=ft.Colors.RED_600)]
        ))

    def mostrar_loja():
        busca = ft.TextField(label="Buscar na loja", prefix_icon=ft.Icons.SEARCH)
        grade = ft.ResponsiveRow(spacing=12, run_spacing=12)
        def carregar(filtro=""):
            produtos = consultar("SELECT * FROM produtos WHERE estoque > 0 ORDER BY nome")
            grade.controls.clear()
            itens = [p for p in produtos if filtro.lower() in p["nome"].lower() or filtro.lower() in p["categoria"].lower()]
            for p in itens:
                grade.controls.append(ft.Container(
                    col={"xs":12,"sm":6,"md":6,"lg":4,"xl":3},
                    padding=16, bgcolor=ft.Colors.WHITE, border_radius=14,
                    border=ft.Border.all(1, ft.Colors.GREY_200),
                    content=ft.Column([
                        ft.Container(height=95, bgcolor=ft.Colors.PINK_50, border_radius=10,
                                     alignment=ft.Alignment.CENTER,
                                     content=ft.Icon(ft.Icons.CHECKROOM, size=42, color=ft.Colors.PINK_400)),
                        ft.Text(p["nome"], weight=ft.FontWeight.BOLD, size=16),
                        ft.Text(p["categoria"], color=ft.Colors.GREY_600, size=12),
                        ft.Text(p["descricao"] or "Produto disponível em nossa loja.", size=12),
                        ft.Text(moeda(p["preco"]), size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.PINK_600),
                        ft.Text(f"Disponível: {p['estoque']}", size=11, color=ft.Colors.GREY_600),
                        ft.FilledButton(content="Adicionar ao carrinho", icon=ft.Icons.ADD_SHOPPING_CART,
                                        on_click=lambda e, item=dict(p): adicionar_carrinho(item))
                    ], spacing=8)
                ))
            if not itens:
                grade.controls.append(ft.Container(content=ft.Text("Nenhum produto disponível."), col=12))
        def buscar(e):
            carregar(busca.value or "")
            page.update()
        busca.on_change = buscar
        carregar()
        conteudo.content = ft.Column([
            ft.Row([ft.Text("Nossa loja", size=23, weight=ft.FontWeight.BOLD), ft.Container(expand=True),
                    ft.OutlinedButton(content="Carrinho", icon=ft.Icons.SHOPPING_CART, on_click=lambda e: navegar(3))]),
            busca, grade
        ], spacing=14, scroll=ft.ScrollMode.AUTO)
        page.update()

    def adicionar_carrinho(p):
        atual = carrinho.get(p["id"], 0)
        registros = consultar("SELECT estoque FROM produtos WHERE id=?", (p["id"],))
        if not registros or atual + 1 > registros[0]["estoque"]:
            aviso("Quantidade solicitada maior que o estoque.", True)
            return
        carrinho[p["id"]] = atual + 1
        aviso(f"{p['nome']} adicionado ao carrinho.")

    def mostrar_carrinho():
        linhas = []
        total = Decimal("0.00")
        removidos = []
        for pid, qtd in list(carrinho.items()):
            p = consultar("SELECT * FROM produtos WHERE id=?", (pid,))
            if p:
                p = p[0]
                subtotal = valor_decimal(p["preco"]) * qtd
                total += subtotal
                linhas.append((p, qtd, subtotal))
            else:
                carrinho.pop(pid, None)
                removidos.append(pid)
        def guardar_nome(e):
            nonlocal nome_cliente
            nome_cliente = e.control.value or ""
        cliente = ft.TextField(label="Nome do cliente", value=nome_cliente, on_change=guardar_nome)
        lista = ft.Column(spacing=8)
        for p, qtd, subtotal in linhas:
            lista.controls.append(ft.Row([
                ft.Text(p["nome"], expand=True),
                ft.Text(f"{qtd} x {moeda(p['preco'])}"),
                ft.Text(moeda(subtotal), weight=ft.FontWeight.BOLD),
                ft.IconButton(ft.Icons.ADD_CIRCLE_OUTLINE, tooltip="Adicionar um",
                              on_click=lambda e, pid=p["id"]: alterar_qtd(pid, 1)),
                ft.IconButton(ft.Icons.REMOVE_CIRCLE_OUTLINE, tooltip="Remover um",
                              on_click=lambda e, pid=p["id"]: alterar_qtd(pid, -1))
            ]))
        def finalizar(e):
            nonlocal nome_cliente
            # Disable repeated clicks while writing the order.
            if botao_finalizar.disabled:
                return
            botao_finalizar.disabled = True
            page.update()
            nome_cliente = cliente.value or ""
            try:
                precos = {p["id"]: valor_decimal(p["preco"]) for p, _, _ in linhas}
                pedido_id = registrar_pedido(nome_cliente, dict(carrinho), precos)
            except (ValueError, sqlite3.Error) as exc:
                mostrar_carrinho()
                aviso(str(exc) if isinstance(exc, ValueError) else "Não foi possível registrar o pedido. Tente novamente.", True)
                return
            carrinho.clear()
            nome_cliente = "Cliente balcão"
            navegar(4)
            aviso(f"Pedido #{pedido_id} registrado com sucesso!")
        botao_finalizar = ft.FilledButton(content="Finalizar pedido", icon=ft.Icons.CHECK_CIRCLE, on_click=finalizar, disabled=not linhas)
        conteudo.content = ft.Column([
            ft.Row([ft.Text("Carrinho de compras", size=23, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True), ft.TextButton(content="Voltar à loja", on_click=lambda e: navegar(1))]),
            cliente,
            lista if linhas else ft.Text("Seu carrinho está vazio."),
            ft.Divider(),
            ft.Row([ft.Text("Total da compra", size=17), ft.Container(expand=True),
                    ft.Text(moeda(total), size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.PINK_600)]),
            botao_finalizar
        ], spacing=16, scroll=ft.ScrollMode.AUTO)
        page.update()
        if removidos:
            aviso("Produtos indisponíveis foram removidos do carrinho.", True)

    def alterar_qtd(pid, delta):
        nova = carrinho.get(pid, 0) + delta
        if nova <= 0:
            carrinho.pop(pid, None)
        else:
            registros = consultar("SELECT estoque FROM produtos WHERE id=?", (pid,))
            if delta > 0 and (not registros or nova > registros[0]["estoque"]):
                aviso("Quantidade solicitada maior que o estoque.", True)
                return
            carrinho[pid] = nova
        mostrar_carrinho()

    def mostrar_pedidos():
        pedidos = consultar("SELECT * FROM pedidos ORDER BY id DESC")
        tabela = ft.DataTable(
            columns=[ft.DataColumn(ft.Text("Pedido")), ft.DataColumn(ft.Text("Cliente")),
                     ft.DataColumn(ft.Text("Data")), ft.DataColumn(ft.Text("Total")),
                     ft.DataColumn(ft.Text("Itens"))],
            rows=[]
        )
        for p in pedidos:
            itens = consultar("SELECT produto_nome,quantidade FROM itens_pedido WHERE pedido_id=?", (p["id"],))
            resumo = ", ".join(f"{i['produto_nome']} ({i['quantidade']})" for i in itens)
            tabela.rows.append(ft.DataRow(cells=[
                ft.DataCell(ft.Text(f"#{p['id']}")), ft.DataCell(ft.Text(p["cliente"])),
                ft.DataCell(ft.Text(p["data"])), ft.DataCell(ft.Text(moeda(p["total"]))),
                ft.DataCell(ft.Text(resumo or "-", max_lines=2))
            ]))
        conteudo.content = ft.Column([
            ft.Text("Pedidos e vendas", size=23, weight=ft.FontWeight.BOLD),
            ft.Text("Histórico de compras finalizadas.", color=ft.Colors.GREY_700),
            ft.Row([tabela], scroll=ft.ScrollMode.AUTO) if pedidos else ft.Text("Nenhum pedido realizado ainda.")
        ], spacing=14, scroll=ft.ScrollMode.AUTO)
        page.update()

    def mostrar_clientes():
        nome = ft.TextField(label="Nome completo")
        telefone = ft.TextField(label="Telefone")
        endereco = ft.TextField(label="Endereço")
        tabela = ft.Column()
        def atualizar():
            tabela.controls.clear()
            for c in consultar("SELECT * FROM clientes ORDER BY nome"):
                tabela.controls.append(ft.ListTile(
                    leading=ft.Icon(ft.Icons.PERSON),
                    title=ft.Text(c["nome"]),
                    subtitle=ft.Text(f"{c['telefone']} • {c['endereco']}"),
                ))
        def salvar(e):
            if not (nome.value or "").strip():
                aviso("Informe o nome do cliente.", True)
                return
            try:
                executar("INSERT INTO clientes(nome,telefone,endereco) VALUES(?,?,?)",
                         (nome.value.strip(), (telefone.value or "").strip(), (endereco.value or "").strip()))
            except sqlite3.Error:
                aviso("Não foi possível cadastrar o cliente.", True)
                return
            nome.value = telefone.value = endereco.value = ""
            atualizar()
            page.update()
            aviso("Cliente cadastrado!")
        atualizar()
        conteudo.content = ft.Column([
            ft.Text("Clientes", size=23, weight=ft.FontWeight.BOLD),
            ft.Text("Cadastro simples de clientes da loja."),
            ft.ResponsiveRow([
                ft.Container(nome, col={"xs":12,"md":4}),
                ft.Container(telefone, col={"xs":12,"md":3}),
                ft.Container(endereco, col={"xs":12,"md":5})
            ]),
            ft.FilledButton(content="Cadastrar cliente", icon=ft.Icons.PERSON_ADD, on_click=salvar),
            ft.Divider(), ft.Text("Clientes cadastrados", size=17, weight=ft.FontWeight.BOLD), tabela
        ], spacing=12, scroll=ft.ScrollMode.AUTO)
        page.update()

    secoes = [
        ("Início", ft.Icons.DASHBOARD, mostrar_dashboard),
        ("Loja virtual", ft.Icons.STOREFRONT, mostrar_loja),
        ("Produtos", ft.Icons.INVENTORY_2, mostrar_produtos),
        ("Carrinho", ft.Icons.SHOPPING_CART, mostrar_carrinho),
        ("Pedidos", ft.Icons.RECEIPT_LONG, mostrar_pedidos),
        ("Clientes", ft.Icons.PEOPLE, mostrar_clientes),
    ]

    def navegar(indice):
        if indice is None or not 0 <= indice < len(secoes):
            return
        titulo_pagina.value = secoes[indice][0]
        nav.selected_index = indice
        secoes[indice][2]()

    nav = ft.NavigationRail(
        selected_index=0, expand=True, label_type=ft.NavigationRailLabelType.NONE,
        min_width=82, min_extended_width=190, extended=True,
        destinations=[ft.NavigationRailDestination(icon=icon, label=nome) for nome, icon, _ in secoes],
        on_change=lambda e: navegar(e.control.selected_index)
    )
    sidebar = ft.Container(
        width=220, bgcolor=ft.Colors.WHITE,
        border=ft.Border.only(right=ft.BorderSide(1, ft.Colors.GREY_200)),
        content=ft.Column([
            ft.Container(padding=20, content=ft.Row([
                ft.Icon(ft.Icons.CHECKROOM, color=ft.Colors.PINK_500, size=30),
                ft.Text("FASHION\nSTORE", size=17, weight=ft.FontWeight.BOLD, color=ft.Colors.PINK_600)
            ])),
            ft.Divider(height=1), nav,
            ft.Container(padding=16, content=ft.Text("Sistema acadêmico • Flet + SQLite", size=10, color=ft.Colors.GREY_600))
        ], expand=True)
    )
    header = ft.Container(
        padding=ft.Padding.symmetric(horizontal=24, vertical=14),
        bgcolor=ft.Colors.WHITE,
        border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.GREY_200)),
        content=ft.Row([titulo_pagina, ft.Container(expand=True),
                        ft.Icon(ft.Icons.ACCOUNT_CIRCLE, color=ft.Colors.PINK_500),
                        ft.Text("Administrador", weight=ft.FontWeight.W_500)])
    )
    page.add(ft.Row([
        sidebar,
        ft.Column([header, conteudo], expand=True, spacing=0)
    ], expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.STRETCH))
    navegar(0)


if __name__ == "__main__":
    ft.run(main)
