# Mouse Battery Monitor

Indicador simples e leve de bateria para mouses sem fio direto na **barra de tarefas do Windows** (System Tray).  
**Não precisa instalar Python, nem rodar comandos.** Basta baixar o instalador e clicar em **Instalar**.

---

## Download e Instalação (Para Usuários)

1. **[Clique aqui para baixar o Instalador (`Instalar_MouseBatteryMonitor.exe`)](https://github.com/danilomc/mouse-battery-monitor/releases/latest/download/Instalar_MouseBatteryMonitor.exe)**  
   *(Ou acesse a página de [Releases](https://github.com/danilomc/mouse-battery-monitor/releases/latest) para baixar manualmente.)*
2. Abra o arquivo **`Instalar_MouseBatteryMonitor.exe`**.  
   *Se o Windows exibir o aviso do SmartScreen ("O Windows protegeu o computador"), clique em **Mais informações** e depois em **Executar assim mesmo**.*
3. Clique em **Instalar**. Pronto! O ícone com a porcentagem da bateria já vai aparecer ao lado do relógio (ou dentro da setinha **`^`** da barra de tarefas).

### Como Desinstalar
- Desinstale normalmente pelo **Painel de Controle / Configurações > Aplicativos** do Windows (procure por **Mouse Battery Monitor**), ou execute o desinstalador instalado em `%LOCALAPPDATA%\MouseBatteryMonitor\Desinstalar_MouseBatteryMonitor.exe`.

---

## Mouses Testados e Compatíveis

### Testados e Confirmados
| Modelo | VID:PID | Driver |
| :--- | :--- | :--- |
| **Delux M900 Pro 8K** | `1D57:FA65` | `DeluxXenta` |
| **Redragon Fyzu Pro / Wireless (Compx)** | `25A7:FA7C` | `CompxNordic` |

### Compatibilidade Esperada (mesma família de receptor/protocolo)
| Modelo / Família | VID:PID | Driver |
| :--- | :--- | :--- |
| **Delux M800 Ultra** | `1D57:FA60` / `1D57:FA2A` ou `3554:F511` | `DeluxXenta` / `CompxNordic` |
| **Delux M900 Pro 1K** | `1D57:FA60` | `DeluxXenta` |
| Outros mouses **Compx / Nordic / Telink / Xenta** | `VID 25A7`, `3554`, `248A`, `373B`, `24AE`, `1D57` | `CompxNordic` / `DeluxXenta` |

> **Seu mouse ainda não aparece?** Baixe e execute o **[`MouseDiagnostico.exe`](https://github.com/danilomc/mouse-battery-monitor/releases/latest/download/MouseDiagnostico.exe)** e envie o arquivo `mouse_diagnostico.txt` gerado na mesma pasta para adicionarmos o suporte.

## Recursos
- **Ícone dinâmico na barra de tarefas**: porcentagem grande e legível com cores por faixa (verde `>= 50%`, amarelo `21–49%`, vermelho `<= 20%`, ciano com raio ao carregar, `?` quando desconectado/em repouso).
- **Detecção automática e hotplug USB**: troca ou reconecta automaticamente ao plugar/desplugar receptores.
- **Notificações do Windows**: alertas de bateria baixa (`<= 20%`), crítica (`<= 10%`) e carga completa (`100%`).
- **Coexiste com o software oficial** do fabricante do mouse.

---

## Para Desenvolvedores (Compilar do Zero)

A interface (`app.pyw`) é desacoplada dos protocolos, que ficam isolados em `drivers/`.

```powershell
pip install -r requirements.txt pyinstaller
python build.py
```

Os executáveis serão gerados em `dist/`. Para rodar direto em Python sem compilar, use `Iniciar Monitor.vbs` ou `python manager.py`.

### Estrutura do Projeto
```text
Mouse Battery Monitor/
├── .github/workflows/release.yml  # Build e Release automáticos no GitHub Actions
├── app.pyw                        # Bandeja do sistema, ícone, menu, notificações e watcher USB
├── manager.py                     # Detecta o mouse conectado e ativa o driver correspondente
├── hid_win.py                     # Enumeração HID e I/O nativo via Windows API (ctypes)
├── installer.py                   # Instalador gráfico (Tkinter)
├── uninstaller.py                 # Desinstalador gráfico (Tkinter)
├── build.py                       # Gera ícone .ico e compila os 3 executáveis via PyInstaller
├── version_info.txt               # Metadados de versão do Windows
├── drivers/
│   ├── __init__.py                # Registro de drivers (REGISTERED_DRIVERS)
│   ├── base.py                    # Interface padrão BaseMouseDriver
│   ├── delux_xenta.py             # Protocolo passivo VID 1D57
│   └── compx_nordic.py            # Protocolo ativo/Feature 0x08 0x04
└── tools/
    ├── discover_mouse.py          # Lista interfaces HID relevantes no terminal
    └── mouse_diagnostico.py       # Ferramenta de diagnóstico portátil
```
