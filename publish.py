import os
import subprocess

os.chdir("/workspaces/core-banking-iso20022-adapter")

# 1. Criar .gitignore profissional para Python
f = open(".gitignore", "w")
f.write("__pycache__/\n*.pyc\n.pytest_cache/\n*.pyo\n.venv/\n")
f.close()

# 2. Remover o cache do rastreamento do Git
subprocess.run(["git", "rm", "-r", "--cached", "."], check=True)

# 3. Adicionar arquivos limpos e fazer Push
subprocess.run(["git", "add", "."], check=True)
subprocess.run(["git", "commit", "-m", "fix: add .gitignore and clean pycache for GitHub Actions CI"], check=True)
subprocess.run(["git", "push", "origin", "main"], check=True)

print("Correcao enviada com sucesso para o GitHub!")