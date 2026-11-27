"""Script de vérification syntaxique de tous les fichiers Python du projet."""
import ast
import os
import sys

root = os.path.dirname(__file__)
errors = []
checked = []

for dirpath, _, filenames in os.walk(root):
    for fname in filenames:
        if not fname.endswith('.py'):
            continue
        fpath = os.path.join(dirpath, fname)
        rel = os.path.relpath(fpath, root)
        try:
            with open(fpath, 'r', encoding='utf-8') as f:
                source = f.read()
            ast.parse(source)
            checked.append(rel)
        except SyntaxError as e:
            errors.append((rel, str(e)))
        except Exception as e:
            errors.append((rel, f"Read error: {e}"))

print(f"✅ {len(checked)} fichiers vérifiés")
if errors:
    print(f"❌ {len(errors)} erreur(s) :")
    for path, msg in errors:
        print(f"  {path}: {msg}")
    sys.exit(1)
else:
    print("🎉 Aucune erreur de syntaxe détectée !")
