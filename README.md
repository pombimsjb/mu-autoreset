# AutoReset (Windows)

Aplicação desktop em Python para monitorar o título de uma janela e, quando encontrar a string `Level: [400]`, enviar a sequência:

1. Enter (abrir chat)
2. `/reset`
3. Enter

## Requisitos

- Windows
- Python 3.10+ (Tkinter incluso)

## Executar

```powershell
python .\autoreset.py
```

## Gerar executável (.exe)

```powershell
python -m pip install --user pyinstaller
python -m PyInstaller --onefile --noconsole --name AutoReset .\autoreset.py
```

O executável gerado fica em:

```text
.\dist\AutoReset.exe
```

Se você quiser gerar com console (para debugar), remova `--noconsole`:

```powershell
python -m PyInstaller --onefile --name AutoReset .\autoreset.py
```

## Como usar

1. Abra o jogo.
2. Clique em **Atualizar Lista** e selecione a janela correta.
3. Confirme/ajuste a **String no título** (padrão `Level: [400]`).
4. Clique em **Ativar / Desativar**.

## Observações importantes

- O app tenta enviar o comando em segundo plano via mensagens do Windows (SendMessageTimeout/WM_CHAR/WM_KEYDOWN/WM_KEYUP).
- Dependendo do jogo (DirectInput / anti-cheat / modo tela cheia exclusivo), ele pode ignorar esses eventos mesmo assim.
