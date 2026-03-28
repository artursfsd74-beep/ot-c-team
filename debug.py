import os, glob

# Удаляем все .pyc файлы рядом с bot.py
for f in glob.glob("*.pyc") + glob.glob("__pycache__/*.pyc"):
    os.remove(f)
    print("Удалён:", f)

# Проверяем реальное содержимое
lines = open('bot.py', encoding='utf-8').readlines()
print('Строк в файле:', len(lines))
print('Последние 5 строк:')
print(''.join(lines[-5:]))
