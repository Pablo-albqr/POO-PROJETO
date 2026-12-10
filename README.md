# Sistema para Bibliotecas

## Versão de terminal com criação de conta

A versão em [`app_terminal/`](app_terminal/README.md) funciona somente com
Python e inclui cadastro de conta, login persistente e gestão de usuários,
autores, categorias e livros. Para executá-la a partir da raiz do repositório:

```console
python app_terminal/main.py
```

Escolha **2 - Criar usuário** no primeiro acesso e depois **1 - Entrar**.
Esta versão não cria login padrão. As contas e cadastros ficam no banco SQLite
`app_terminal/dados/biblioteca.db`, ignorado pelo Git. A interface gráfica
(Tkinter) usa o mesmo banco: `python app_terminal/gui.py`. Para testar esta versão:

```console
cd app_terminal
python -m unittest discover -s tests -v
```

As instruções abaixo descrevem a versão original mantida na raiz do projeto.

Trabalho de Programação Orientada a Objetos (POO) — sistema de gerenciamento
de biblioteca com CRUD de usuários, autores, categorias e livros, controle
de empréstimos/devoluções/renovações, relatórios e autenticação com níveis
de acesso.

## Arquitetura

O projeto segue uma arquitetura em camadas, separando responsabilidades:

```
biblioteca/
├── main.py            # Ponto de entrada da aplicação
├── menu.py             # Camada de apresentação (CLI)
├── data/                # Banco SQLite (biblioteca.db) e CSVs antigos
├── migrar_csv.py       # Importa os CSVs antigos para o SQLite
├── models/              # Entidades de domínio (dataclasses)
├── repository/           # Acesso a dados (padrão Repository) e esquema SQLite (banco.py)
├── services/              # Regras de negócio
├── utils/                  # Constantes, validações e geração de IDs
└── tests/                    # Testes unitários (unittest)
```

- **models/**: representam as entidades do domínio (`Usuario`, `Autor`,
  `Categoria`, `Livro`/`Exemplar`, `Emprestimo`, `Funcionario`), com métodos
  `to_dict`/`from_dict` para conversão de/para o banco.
- **repository/**: cada repositório herda de `BaseRepository`, uma classe
  genérica que implementa o CRUD em SQLite (`sqlite3`, biblioteca padrão).
  O esquema das tabelas está em `repository/banco.py`: `autores`,
  `categorias`, `usuarios`, `funcionarios`, `livros`, `exemplares` e
  `emprestimos`, com chaves primárias, `UNIQUE`, `CHECK` (ex.: RN04) e
  chaves estrangeiras (livro → autor/categoria; exemplar → livro).
- **services/**: implementam as regras de negócio (RNs) e orquestram os
  repositórios. É aqui que ficam as validações (ex.: limite de 5 livros por
  usuário, cálculo de multa, bloqueio de renovação por reserva, etc.).
- **menu.py**: interface de linha de comando que apenas coleta entradas do
  usuário e delega para os services — sem lógica de negócio.

## Como executar

Requer apenas Python 3.10+ (usa apenas a biblioteca padrão, sem
dependências externas).

### Com VS Code

1. Abra a pasta do projeto no VS Code.
2. Instale a extensão Python da Microsoft.
3. Quando o VS Code pedir para selecionar um interpretador, escolha a opção para instalar ou selecionar o Python.
4. Se aparecer a opção "Install Python", clique nela.
5. Aguarde a instalação do interpretador pelo próprio VS Code.
6. Depois use o botão "Run and Debug" ou a opção "Run Biblioteca".

Se o VS Code não mostrar a opção automaticamente, abra a paleta de comandos com Ctrl+Shift+P e procure por:
- "Python: Select Interpreter"
- ou "Python: Create Environment"

### Terminal

```bash
cd biblioteca

# Linux/macOS
python3 main.py

# Windows (PowerShell)
py main.py
# ou
python main.py
```

Se o terminal retornar mensagens como "Python not found" ou "py is not recognized",
o Python não está corretamente instalado ou não está no PATH do sistema. Nesse caso,
instale o Python 3.10+ em https://www.python.org/ e marque a opção "Add Python to PATH"
durante a instalação.

O banco `data/biblioteca.db` é criado automaticamente na primeira execução.
Para aproveitar cadastros feitos na época dos CSVs, rode uma vez
`python migrar_csv.py` (pode ser repetido sem duplicar dados).

**Primeiro acesso:** o sistema não vem com nenhum usuário pronto. Na primeira
execução ele pede que você crie o **seu** administrador (nome, login e senha com
confirmação). A conta fica gravada no banco, e nas próximas vezes basta fazer login.

**Segurança do login:**
- Ao digitar a senha, cada tecla aparece como `*` (e o Backspace funciona); a senha em si
  nunca é exibida e só o hash é gravado (RNF02). Em terminais que não permitem isso
  (alguns consoles de IDE), o sistema usa a digitação sem eco do Python.
- Após **3 erros seguidos no mesmo login**, ele fica **bloqueado por 30 segundos**.
  O bloqueio é gravado no banco, então fechar e abrir o programa não o contorna.
  A senha correta também é recusada durante o bloqueio.
- Em **Minha conta** (opção 6) cada funcionário troca a própria senha, informando a atual.
  O administrador pode redefinir a senha de outro funcionário em *Gestão de Funcionários*,
  o que também desbloqueia o login dele.
- A opção **Trocar de usuário** (7) encerra a sessão e volta para o login sem fechar o programa.

## Como rodar os testes

```bash
cd biblioteca
python3 -m unittest discover -s tests -v
```

## Cobertura de requisitos

| Módulo | Requisitos cobertos |
|---|---|
| Gestão de Usuários | RF01–RF05, RN01, RN02 |
| Gestão do Acervo | RF06–RF15, RN03, RN04 |
| Consulta e Pesquisa | RF16–RF19 |
| Empréstimos | RF20–RF23, RN05, RN06 |
| Devoluções e Renovações | RF24–RF27, RN07, RN08 |
| Relatórios | RF28–RF31 |
| Segurança e Controle de Acesso | RF32, RF33, RNF02, RNF03 |

### Observações de implementação

- **Níveis de acesso (RF33/RNF03):** o **administrador** faz tudo e é o único que
  exclui registros (usuários, autores, categorias e livros) e gerencia funcionários
  (menu 5 do sistema). O **bibliotecário** cadastra, consulta e atualiza registros,
  pesquisa, empresta, devolve, renova, quita pendências e vê relatórios. O nível é
  conferido no banco a cada ação, então rebaixar ou excluir um funcionário vale
  na hora. O sistema nunca fica sem administrador.
- **Pendências (RN02):** devolver com atraso gera multa e marca o usuário com
  pendência, o que bloqueia novos empréstimos. A pendência é removida em
  *Gestão de Usuários → Quitar pendência*, desde que o usuário não tenha livros em atraso.
- **Transações:** empréstimo, devolução e renovação gravam em várias tabelas dentro
  de uma única transação SQLite (tudo ou nada). Elas também travam o banco para
  escrita desde o início, então dois terminais não emprestam o mesmo exemplar (RN06).
- **Exemplares (RF13):** o menu de livros permite adicionar e remover exemplares
  (só os disponíveis podem ser removidos).
- **RN05** (prazo de 14 dias) e **RN08** (multa por atraso) estão
  centralizados em `utils/constantes.py`, facilitando ajustes de política.
- **RN07** (bloqueio de renovação por reserva de terceiros) é suportado por
  uma estrutura simples de reservas em memória em `EmprestimoService`; o
  projeto não implementa uma tela de reservas dedicada, já que ela não
  consta nos requisitos funcionais, mas a regra de negócio já está pronta
  para ser conectada a um futuro módulo de reservas.
- **RNF01** (consultas em até 2 segundos) é atendida com consultas
  SQL indexadas (`idx_livros_titulo`, etc.) sobre o SQLite.
- **RNF02** (senhas seguras): as senhas de funcionários nunca são
  armazenadas em texto puro — apenas o hash SHA-256 é persistido.
