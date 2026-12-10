"""
Importa os cadastros antigos (pasta `data/*.csv`) para o banco SQLite.

Execute uma vez, na raiz do projeto:
    python migrar_csv.py

Registros com id já existente no banco são ignorados; os CSVs não são alterados.
"""

import csv
import os

from repository.autor_repository import AutorRepository
from repository.categoria_repository import CategoriaRepository
from repository.emprestimo_repository import EmprestimoRepository
from repository.funcionario_repository import FuncionarioRepository
from repository.livro_repository import LivroRepository
from repository.usuario_repository import UsuarioRepository
from models.autor import Autor
from models.categoria import Categoria
from models.emprestimo import Emprestimo
from models.funcionario import Funcionario
from models.livro import Livro
from models.usuario import Usuario
from utils.constantes import DATA_DIR

# Ordem importa por causa das chaves estrangeiras (livros dependem de autores/categorias).
ORDEM = [
    ("autores.csv", Autor, AutorRepository),
    ("categorias.csv", Categoria, CategoriaRepository),
    ("usuarios.csv", Usuario, UsuarioRepository),
    ("funcionarios.csv", Funcionario, FuncionarioRepository),
    ("livros.csv", Livro, LivroRepository),
    ("emprestimos.csv", Emprestimo, EmprestimoRepository),
]


def migrar(pasta_csv: str = DATA_DIR, caminho_banco=None) -> dict:
    resumo = {}
    for arquivo, model, repositorio_cls in ORDEM:
        repositorio = repositorio_cls(caminho_banco)
        importados = ignorados = 0
        caminho = os.path.join(pasta_csv, arquivo)
        if os.path.exists(caminho):
            with open(caminho, newline="", encoding="utf-8") as f:
                for linha in csv.DictReader(f):
                    if not linha.get("id"):
                        continue
                    item = model.from_dict(linha)
                    try:
                        if repositorio.existe(item.id):
                            ignorados += 1
                        else:
                            repositorio.salvar(item)
                            importados += 1
                    except ValueError:  # e-mail/login duplicado, referência inexistente...
                        ignorados += 1
        resumo[arquivo] = (importados, ignorados)
    return resumo


if __name__ == "__main__":
    for arquivo, (ok, ign) in migrar().items():
        print(f"{arquivo}: {ok} importado(s), {ign} ignorado(s)")
    print("Migração concluída. Os arquivos CSV não foram alterados.")
