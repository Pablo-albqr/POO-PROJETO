"""
Interface de linha de comando (CLI) do Sistema para Bibliotecas.

Este módulo é responsável apenas pela interação com o usuário
(entrada/saída via terminal). Toda a lógica de negócio fica nas
camadas de service, mantendo a separação de responsabilidades.
"""

from models.funcionario import Funcionario
from services.autenticacao_service import AutenticacaoService, LoginBloqueadoError
from services.autor_service import AutorService
from services.categoria_service import CategoriaService
from services.emprestimo_service import EmprestimoService
from services.livro_service import LivroService
from services.usuario_service import UsuarioService
from utils.constantes import MAX_TENTATIVAS_LOGIN, NIVEIS_ACESSO
from utils.entrada import ler_senha


class Menu:
    def __init__(self):
        self.autenticacao_service = AutenticacaoService()
        self.usuario_service = UsuarioService()
        self.autor_service = AutorService()
        self.categoria_service = CategoriaService()
        self.livro_service = LivroService()
        self.emprestimo_service = EmprestimoService(usuario_service=self.usuario_service)

        self.funcionario_logado: Funcionario | None = None

    # ------------------------------------------------------------------
    # Primeiro acesso / login
    # ------------------------------------------------------------------
    def _eh_administrador(self) -> bool:
        """RF33/RNF03 - consulta o nível atual do funcionário logado no banco."""
        return self.autenticacao_service.verificar_autorizacao(self.funcionario_logado)

    @staticmethod
    def _pedir_senha_confirmada(rotulo: str = "Senha") -> str | None:
        """Pede a senha duas vezes (sem exibir). Retorna None se as duas não conferirem."""
        senha = ler_senha(f"{rotulo}: ")
        if ler_senha("Confirme a senha: ") != senha:
            print(">> As senhas não conferem.")
            return None
        return senha

    def _primeiro_acesso(self) -> bool:
        """Sistema sem funcionários: o próprio usuário cria o administrador (fica salvo no banco)."""
        print("\n=== PRIMEIRO ACESSO ===")
        print("Ainda não há nenhum funcionário cadastrado.")
        print("Crie o administrador do sistema (deixe o nome em branco para sair).")
        while True:
            nome = input("Seu nome: ").strip()
            if not nome:
                return False
            login = input("Login desejado: ").strip()
            senha = self._pedir_senha_confirmada()
            if senha is None:
                continue
            try:
                self.funcionario_logado = self.autenticacao_service.cadastrar_primeiro_administrador(
                    nome, login, senha
                )
            except ValueError as erro:
                print(f">> Erro: {erro}")
                continue
            print(f">> Administrador criado! Bem-vindo(a), {self.funcionario_logado.nome}.")
            return True

    def _tela_login(self) -> bool | None:
        """True = autenticou · False = errou · None = quer sair (login em branco)."""
        print("\n=== LOGIN ===")
        login = input("Login (em branco para sair): ").strip()
        if not login:
            return None
        senha = ler_senha("Senha: ")
        try:
            funcionario = self.autenticacao_service.autenticar(login, senha)
        except LoginBloqueadoError as erro:
            print(f">> {erro}")
            return False
        if funcionario is None:
            print(">> Login ou senha inválidos.")
            return False
        self.funcionario_logado = funcionario
        print(f">> Bem-vindo(a), {funcionario.nome} ({funcionario.nivel_acesso})!")
        return True

    def _autenticar_sessao(self) -> bool:
        """Primeiro acesso ou login. Retorna False se o usuário desistiu ou excedeu as tentativas."""
        if not self.autenticacao_service.existe_funcionario():
            return self._primeiro_acesso()
        for _ in range(MAX_TENTATIVAS_LOGIN):
            resultado = self._tela_login()
            if resultado is None:
                return False
            if resultado:
                return True
        print(">> Número de tentativas excedido. Encerrando o sistema.")
        return False

    # ------------------------------------------------------------------
    # Loop principal
    # ------------------------------------------------------------------
    def executar(self) -> None:
        print("=== SISTEMA PARA BIBLIOTECAS ===")
        while True:
            if not self._autenticar_sessao():
                break
            if self._loop_principal() == "sair":
                print("Até logo!")
                break
            # "Trocar de usuário": encerra a sessão e volta para a tela de login.
            self.funcionario_logado = None
            print(">> Sessão encerrada.")

    def _loop_principal(self) -> str:
        """Menu principal. Retorna 'sair' (fechar o sistema) ou 'trocar' (voltar ao login)."""
        while True:
            self._exibir_menu_principal()
            opcao = input("Escolha uma opção: ").strip()

            if opcao == "1":
                self._menu_usuarios()
            elif opcao == "2":
                self._menu_acervo()
            elif opcao == "3":
                self._menu_emprestimos()
            elif opcao == "4":
                self._menu_relatorios()
            elif opcao == "5":
                self._menu_funcionarios()
            elif opcao == "6":
                self._minha_conta()
            elif opcao == "7":
                return "trocar"
            elif opcao == "0":
                return "sair"
            else:
                print(">> Opção inválida.")

    def _exibir_menu_principal(self) -> None:
        print("\n===== MENU PRINCIPAL =====")
        print("1 - Gestão de Usuários")
        print("2 - Gestão do Acervo (livros, autores, categorias)")
        print("3 - Empréstimos, Devoluções e Renovações")
        print("4 - Relatórios")
        print("5 - Gestão de Funcionários (somente administrador)")
        print("6 - Minha conta (alterar senha)")
        print("7 - Trocar de usuário")
        print("0 - Sair do sistema")

    # ------------------------------------------------------------------
    # 1. Usuários (RF01-RF05)
    # ------------------------------------------------------------------
    def _menu_usuarios(self) -> None:
        while True:
            print("\n--- GESTÃO DE USUÁRIOS ---")
            print("1 - Cadastrar usuário")
            print("2 - Consultar usuários")
            print("3 - Atualizar usuário")
            print("4 - Excluir usuário (somente administrador)")
            print("5 - Quitar pendência de usuário")
            print("0 - Voltar")
            opcao = input("Escolha uma opção: ").strip()

            if opcao == "1":
                self._cadastrar_usuario()
            elif opcao == "2":
                self._consultar_usuarios()
            elif opcao == "3":
                self._atualizar_usuario()
            elif opcao == "4":
                self._excluir_usuario()
            elif opcao == "5":
                self._quitar_pendencia()
            elif opcao == "0":
                break
            else:
                print(">> Opção inválida.")

    def _cadastrar_usuario(self) -> None:
        try:
            nome = input("Nome: ").strip()
            email = input("E-mail: ").strip()
            telefone = input("Telefone (opcional): ").strip()
            usuario = self.usuario_service.cadastrar_usuario(nome, email, telefone)
            print(f">> Usuário cadastrado com sucesso: {usuario}")
        except ValueError as erro:
            print(f">> Erro: {erro}")

    def _consultar_usuarios(self) -> None:
        usuarios = self.usuario_service.consultar_usuarios()
        if not usuarios:
            print(">> Nenhum usuário cadastrado.")
        for usuario in usuarios:
            print(f"  {usuario}")

    def _atualizar_usuario(self) -> None:
        usuario_id = input("ID do usuário: ").strip()
        print("(deixe em branco para não alterar um campo)")
        nome = input("Novo nome: ").strip() or None
        email = input("Novo e-mail: ").strip() or None
        telefone = input("Novo telefone: ").strip() or None
        try:
            usuario = self.usuario_service.atualizar_usuario(usuario_id, nome, email, telefone)
            print(f">> Usuário atualizado: {usuario}")
        except ValueError as erro:
            print(f">> Erro: {erro}")

    def _quitar_pendencia(self) -> None:
        usuario_id = input("ID do usuário: ").strip()
        try:
            usuario = self.usuario_service.quitar_pendencia(usuario_id)
            print(f">> Pendência quitada. {usuario}")
        except ValueError as erro:
            print(f">> Erro: {erro}")

    def _excluir_usuario(self) -> None:
        usuario_id = input("ID do usuário: ").strip()
        try:
            autorizado = self._eh_administrador()
            if self.usuario_service.excluir_usuario(usuario_id, funcionario_autorizado=autorizado):
                print(">> Usuário excluído com sucesso.")
            else:
                print(">> Usuário não encontrado.")
        except (ValueError, PermissionError) as erro:
            print(f">> Erro: {erro}")

    # ------------------------------------------------------------------
    # 2. Acervo: autores, categorias e livros
    # ------------------------------------------------------------------
    def _menu_acervo(self) -> None:
        while True:
            print("\n--- GESTÃO DO ACERVO ---")
            print("1 - Autores")
            print("2 - Categorias")
            print("3 - Livros")
            print("4 - Pesquisar livros")
            print("0 - Voltar")
            opcao = input("Escolha uma opção: ").strip()

            if opcao == "1":
                self._menu_autores()
            elif opcao == "2":
                self._menu_categorias()
            elif opcao == "3":
                self._menu_livros()
            elif opcao == "4":
                self._menu_pesquisa_livros()
            elif opcao == "0":
                break
            else:
                print(">> Opção inválida.")

    # -- Autores (RF06/RF07/RF09/RF14/RF15) -----------------------------
    def _menu_autores(self) -> None:
        while True:
            print("\n-- AUTORES --")
            print("1 - Cadastrar autor")
            print("2 - Consultar autores")
            print("3 - Atualizar autor")
            print("4 - Remover autor (somente administrador)")
            print("0 - Voltar")
            opcao = input("Escolha uma opção: ").strip()

            if opcao == "1":
                try:
                    nome = input("Nome do autor: ").strip()
                    nacionalidade = input("Nacionalidade (opcional): ").strip()
                    biografia = input("Biografia (opcional): ").strip()
                    autor = self.autor_service.cadastrar_autor(nome, nacionalidade, biografia)
                    print(f">> Autor cadastrado: {autor}")
                except ValueError as erro:
                    print(f">> Erro: {erro}")
            elif opcao == "2":
                autores = self.autor_service.consultar_autores()
                if not autores:
                    print(">> Nenhum autor cadastrado.")
                for autor in autores:
                    print(f"  {autor}")
            elif opcao == "3":
                autor_id = input("ID do autor: ").strip()
                nome = input("Novo nome (branco p/ manter): ").strip() or None
                nacionalidade = input("Nova nacionalidade (branco p/ manter): ").strip() or None
                try:
                    autor = self.autor_service.atualizar_autor(autor_id, nome, nacionalidade)
                    print(f">> Autor atualizado: {autor}")
                except ValueError as erro:
                    print(f">> Erro: {erro}")
            elif opcao == "4":
                autor_id = input("ID do autor: ").strip()
                try:
                    if self.autor_service.excluir_autor(autor_id, self._eh_administrador()):
                        print(">> Autor removido com sucesso.")
                    else:
                        print(">> Autor não encontrado.")
                except (ValueError, PermissionError) as erro:
                    print(f">> Erro: {erro}")
            elif opcao == "0":
                break
            else:
                print(">> Opção inválida.")

    # -- Categorias (RF10/RF11) ------------------------------------------
    def _menu_categorias(self) -> None:
        while True:
            print("\n-- CATEGORIAS --")
            print("1 - Cadastrar categoria")
            print("2 - Consultar categorias")
            print("3 - Remover categoria (somente administrador)")
            print("0 - Voltar")
            opcao = input("Escolha uma opção: ").strip()

            if opcao == "1":
                try:
                    nome = input("Nome da categoria: ").strip()
                    descricao = input("Descrição (opcional): ").strip()
                    categoria = self.categoria_service.cadastrar_categoria(nome, descricao)
                    print(f">> Categoria cadastrada: {categoria}")
                except ValueError as erro:
                    print(f">> Erro: {erro}")
            elif opcao == "2":
                categorias = self.categoria_service.consultar_categorias()
                if not categorias:
                    print(">> Nenhuma categoria cadastrada.")
                for categoria in categorias:
                    print(f"  {categoria}")
            elif opcao == "3":
                categoria_id = input("ID da categoria: ").strip()
                try:
                    if self.categoria_service.excluir_categoria(categoria_id, self._eh_administrador()):
                        print(">> Categoria removida com sucesso.")
                    else:
                        print(">> Categoria não encontrada.")
                except (ValueError, PermissionError) as erro:
                    print(f">> Erro: {erro}")
            elif opcao == "0":
                break
            else:
                print(">> Opção inválida.")

    # -- Livros (RF06/RF08/RF12/RF13) -------------------------------------
    def _menu_livros(self) -> None:
        while True:
            print("\n-- LIVROS --")
            print("1 - Cadastrar livro")
            print("2 - Consultar livros")
            print("3 - Atualizar livro")
            print("4 - Remover livro (somente administrador)")
            print("5 - Adicionar exemplares")
            print("6 - Remover exemplar")
            print("0 - Voltar")
            opcao = input("Escolha uma opção: ").strip()

            if opcao == "1":
                self._cadastrar_livro()
            elif opcao == "2":
                self._listar_livros(self.livro_service.consultar_livros())
            elif opcao == "3":
                self._atualizar_livro()
            elif opcao == "4":
                livro_id = input("ID do livro: ").strip()
                try:
                    if self.livro_service.excluir_livro(livro_id, self._eh_administrador()):
                        print(">> Livro removido com sucesso.")
                    else:
                        print(">> Livro não encontrado.")
                except (ValueError, PermissionError) as erro:
                    print(f">> Erro: {erro}")
            elif opcao == "5":
                livro_id = input("ID do livro: ").strip()
                try:
                    quantidade = int(input("Quantidade de exemplares a adicionar: ").strip())
                    livro = self.livro_service.adicionar_exemplares(livro_id, quantidade)
                    print(f">> Exemplares adicionados. {livro}")
                except (ValueError, TypeError) as erro:
                    print(f">> Erro: {erro}")
            elif opcao == "6":
                self._remover_exemplar()
            elif opcao == "0":
                break
            else:
                print(">> Opção inválida.")

    def _remover_exemplar(self) -> None:
        """RF13 - controle da quantidade de exemplares (só remove exemplares disponíveis)."""
        livro_id = input("ID do livro: ").strip()
        livro = self.livro_service.buscar_livro_por_id(livro_id)
        if livro is None:
            print(">> Livro não encontrado.")
            return
        if not livro.exemplares:
            print(">> Este livro não possui exemplares.")
            return
        print(f"  {livro}")
        for exemplar in livro.exemplares:
            print(f"    {exemplar.id} ({exemplar.status})")
        exemplar_id = input("ID do exemplar a remover: ").strip()
        try:
            livro = self.livro_service.remover_exemplar(livro_id, exemplar_id)
            print(f">> Exemplar removido. {livro}")
        except ValueError as erro:
            print(f">> Erro: {erro}")

    def _cadastrar_livro(self) -> None:
        try:
            titulo = input("Título: ").strip()
            autor_id = input("ID do autor: ").strip()
            categoria_id = input("ID da categoria: ").strip()
            ano_publicacao = input("Ano de publicação (opcional): ").strip()
            isbn = input("ISBN (opcional): ").strip()
            quantidade = input("Quantidade de exemplares [1]: ").strip()
            quantidade = int(quantidade) if quantidade else 1

            livro = self.livro_service.cadastrar_livro(
                titulo, autor_id, categoria_id, ano_publicacao, isbn, quantidade
            )
            print(f">> Livro cadastrado: {livro}")
        except ValueError as erro:
            print(f">> Erro: {erro}")

    def _atualizar_livro(self) -> None:
        livro_id = input("ID do livro: ").strip()
        print("(deixe em branco para não alterar um campo)")
        titulo = input("Novo título: ").strip() or None
        autor_id = input("Novo ID de autor: ").strip() or None
        categoria_id = input("Novo ID de categoria: ").strip() or None
        try:
            livro = self.livro_service.atualizar_livro(livro_id, titulo, autor_id, categoria_id)
            print(f">> Livro atualizado: {livro}")
        except ValueError as erro:
            print(f">> Erro: {erro}")

    def _listar_livros(self, livros) -> None:
        if not livros:
            print(">> Nenhum livro encontrado.")
        for livro in livros:
            print(f"  {livro}")

    # -- Pesquisa (RF16-RF19) ---------------------------------------------
    def _menu_pesquisa_livros(self) -> None:
        print("\n-- PESQUISAR LIVROS --")
        print("1 - Por título")
        print("2 - Por autor (ID)")
        print("3 - Por categoria (ID)")
        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            termo = input("Título (ou parte dele): ").strip()
            self._listar_livros(self.livro_service.pesquisar_por_titulo(termo))
        elif opcao == "2":
            autor_id = input("ID do autor: ").strip()
            self._listar_livros(self.livro_service.pesquisar_por_autor(autor_id))
        elif opcao == "3":
            categoria_id = input("ID da categoria: ").strip()
            self._listar_livros(self.livro_service.pesquisar_por_categoria(categoria_id))
        else:
            print(">> Opção inválida.")

    # ------------------------------------------------------------------
    # 3. Empréstimos / Devoluções / Renovações
    # ------------------------------------------------------------------
    def _menu_emprestimos(self) -> None:
        while True:
            print("\n--- EMPRÉSTIMOS / DEVOLUÇÕES / RENOVAÇÕES ---")
            print("1 - Registrar empréstimo")
            print("2 - Registrar devolução")
            print("3 - Renovar empréstimo")
            print("0 - Voltar")
            opcao = input("Escolha uma opção: ").strip()

            if opcao == "1":
                try:
                    usuario_id = input("ID do usuário: ").strip()
                    livro_id = input("ID do livro: ").strip()
                    emprestimo = self.emprestimo_service.registrar_emprestimo(usuario_id, livro_id)
                    print(f">> Empréstimo registrado: {emprestimo}")
                except ValueError as erro:
                    print(f">> Erro: {erro}")
            elif opcao == "2":
                try:
                    emprestimo_id = input("ID do empréstimo: ").strip()
                    emprestimo = self.emprestimo_service.registrar_devolucao(emprestimo_id)
                    if emprestimo.multa > 0:
                        print(f">> Devolução registrada com atraso. Multa: R$ {emprestimo.multa:.2f}")
                    else:
                        print(">> Devolução registrada com sucesso.")
                except ValueError as erro:
                    print(f">> Erro: {erro}")
            elif opcao == "3":
                try:
                    emprestimo_id = input("ID do empréstimo: ").strip()
                    emprestimo = self.emprestimo_service.renovar_emprestimo(emprestimo_id)
                    print(f">> Empréstimo renovado. Nova devolução: {emprestimo.data_prevista_devolucao}")
                except ValueError as erro:
                    print(f">> Erro: {erro}")
            elif opcao == "0":
                break
            else:
                print(">> Opção inválida.")

    # ------------------------------------------------------------------
    # 4. Relatórios (RF28-RF31)
    # ------------------------------------------------------------------
    def _menu_relatorios(self) -> None:
        while True:
            print("\n--- RELATÓRIOS ---")
            print("1 - Livros emprestados")
            print("2 - Livros atrasados")
            print("3 - Usuários com pendências")
            print("4 - Estatísticas do acervo")
            print("0 - Voltar")
            opcao = input("Escolha uma opção: ").strip()

            if opcao == "1":
                for emprestimo in self.emprestimo_service.relatorio_emprestados():
                    print(f"  {emprestimo}")
            elif opcao == "2":
                for emprestimo in self.emprestimo_service.relatorio_atrasados():
                    print(f"  {emprestimo}")
            elif opcao == "3":
                for usuario in self.usuario_service.listar_usuarios_com_pendencias():
                    print(f"  {usuario}")
            elif opcao == "4":
                estatisticas = self.livro_service.estatisticas_acervo()
                for chave, valor in estatisticas.items():
                    print(f"  {chave}: {valor}")
            elif opcao == "0":
                break
            else:
                print(">> Opção inválida.")

    # ------------------------------------------------------------------
    # 5. Funcionários (RF32/RF33) - somente administrador
    # ------------------------------------------------------------------
    def _menu_funcionarios(self) -> None:
        if not self._eh_administrador():
            print(">> Acesso restrito a administradores.")
            return
        while True:
            print("\n--- GESTÃO DE FUNCIONÁRIOS ---")
            print("1 - Cadastrar funcionário")
            print("2 - Consultar funcionários")
            print("3 - Alterar nível de acesso")
            print("4 - Excluir funcionário")
            print("5 - Redefinir senha de funcionário")
            print("0 - Voltar")
            opcao = input("Escolha uma opção: ").strip()

            try:
                if opcao == "1":
                    nome = input("Nome: ").strip()
                    login = input("Login: ").strip()
                    senha = ler_senha("Senha (mín. 4 caracteres): ").strip()
                    nivel = self._pedir_nivel_acesso()
                    funcionario = self.autenticacao_service.criar_funcionario(
                        self.funcionario_logado, nome, login, senha, nivel
                    )
                    print(f">> Funcionário cadastrado: {funcionario}")
                elif opcao == "2":
                    for funcionario in self.autenticacao_service.consultar_funcionarios():
                        print(f"  {funcionario} - login: {funcionario.login}")
                elif opcao == "3":
                    funcionario_id = input("ID do funcionário: ").strip()
                    nivel = self._pedir_nivel_acesso()
                    funcionario = self.autenticacao_service.alterar_nivel_acesso(
                        self.funcionario_logado, funcionario_id, nivel
                    )
                    print(f">> Nível alterado: {funcionario}")
                elif opcao == "4":
                    funcionario_id = input("ID do funcionário: ").strip()
                    if self.autenticacao_service.excluir_funcionario(self.funcionario_logado, funcionario_id):
                        print(">> Funcionário excluído com sucesso.")
                    else:
                        print(">> Funcionário não encontrado.")
                elif opcao == "5":
                    funcionario_id = input("ID do funcionário: ").strip()
                    nova = self._pedir_senha_confirmada("Nova senha")
                    if nova is not None:
                        funcionario = self.autenticacao_service.redefinir_senha(
                            self.funcionario_logado, funcionario_id, nova
                        )
                        print(f">> Senha redefinida para {funcionario.nome}.")
                elif opcao == "0":
                    break
                else:
                    print(">> Opção inválida.")
            except (ValueError, PermissionError) as erro:
                print(f">> Erro: {erro}")

    @staticmethod
    def _pedir_nivel_acesso() -> str:
        padrao = NIVEIS_ACESSO[1]  # bibliotecário
        nivel = input(f"Nível de acesso {NIVEIS_ACESSO} [{padrao}]: ").strip().lower()
        return nivel or padrao

    # ------------------------------------------------------------------
    # 6. Minha conta
    # ------------------------------------------------------------------
    def _minha_conta(self) -> None:
        f = self.funcionario_logado
        print("\n--- MINHA CONTA ---")
        print(f"Nome: {f.nome} | Login: {f.login} | Nível: {f.nivel_acesso}")
        if input("Deseja alterar sua senha? (s/n): ").strip().lower() != "s":
            return
        atual = ler_senha("Senha atual: ")
        nova = self._pedir_senha_confirmada("Nova senha")
        if nova is None:
            return
        try:
            self.autenticacao_service.alterar_senha(f, atual, nova)
            print(">> Senha alterada com sucesso.")
        except ValueError as erro:
            print(f">> Erro: {erro}")
