# Mouse Battery Monitor

Monitor genérico e modular de bateria para mouses sem fio na **bandeja do sistema (System Tray)** do Windows.

A interface (`app.pyw`) é totalmente desacoplada dos protocolos dos mouses. Cada família de chipset/receptor fica isolada em um módulo dentro de `drivers/`, permitindo adicionar novos modelos e marcas sem poluir o programa principal.

## Mouses Testados e Compatíveis

### Testados e Confirmados
| Modelo | VID:PID | Driver | Protocolo |
| :--- | :--- | :--- | :--- |
| **Delux M900 Pro 8K** | `1D57:FA65` | `DeluxXenta` | Relatório HID passivo (5 bytes, `UsagePage=0x000A`) |
| **Redragon Fyzu Pro / Wireless (Compx)** | `25A7:FA7C` | `CompxNordic` | Consulta Feature+Input (17 bytes, `08 04 ... 49` -> `09 04`) |

### Compatibilidade Esperada (mesma família de receptor/protocolo)
| Modelo / Família | VID:PID | Driver |
| :--- | :--- | :--- |
| **Delux M800 Ultra** | `1D57:FA60` / `1D57:FA2A` ou `3554:F511` | `DeluxXenta` / `CompxNordic` |
| **Delux M900 Pro 1K** | `1D57:FA60` | `DeluxXenta` |
| Outros mouses **Compx / Nordic / Telink / Xenta** | `VID 25A7`, `3554`, `248A`, `373B`, `24AE`, `1D57` | `CompxNordic` / `DeluxXenta` |

## Recursos
- **Ícone dinâmico de alto contraste na barra de tarefas**: exibe a porcentagem da bateria com cores por faixa (verde `>= 50%`, amarelo `21–49%`, vermelho `<= 20%`, ciano com raio ao carregar, `?` quando desconectado/em repouso).
- **Detecção automática de mouse e hotplug USB (`WM_DEVICECHANGE`)**: troca ou reconecta automaticamente ao plugar/desplugar receptores.
- **Notificações nativas do Windows**: alertas de bateria baixa (`<= 20%`), crítica (`<= 10%`) e carga completa (`100%`).
- **Coexistência com softwares oficiais**: abre interfaces HID em modo compartilhado (`FILE_SHARE_READ | FILE_SHARE_WRITE`).

## Instalação Rápida (Windows)
1. Tenha o **Python 3.10+** instalado (com **Add Python to PATH** marcado).
2. Execute **`Instalar Monitor.bat`**. Ele vai:
   - Instalar as dependências (`pystray`, `pillow`, `psutil`).
   - Registrar a inicialização automática com o Windows.
   - Iniciar o monitor imediatamente na bandeja do sistema.

## Uso Manual e Desinstalação
- **Iniciar em segundo plano**: `Iniciar Monitor.vbs` ou `Iniciar Monitor.bat`.
- **Parar o monitor**: botão direito no ícone -> **Sair**, ou execute `Parar Monitor.bat`.
- **Desinstalar** (para o processo, remove autostart do Registro e limpa logs/config): execute **`Desinstalar Monitor.bat`**.
- **Testar leitura via terminal**:
  ```powershell
  python manager.py
  ```

## Estrutura do Projeto
```text
Mouse Battery Monitor/
├── app.pyw                    # Bandeja do sistema, ícone, menu, notificações, autostart e watcher USB
├── manager.py                 # Detecta o mouse conectado e ativa o driver correspondente
├── hid_win.py                 # Enumeração HID e I/O overlapped/Feature nativo via Windows API (ctypes)
├── drivers/
│   ├── __init__.py            # Registro de drivers (REGISTERED_DRIVERS)
│   ├── base.py                # Interface padrão BaseMouseDriver
│   ├── delux_xenta.py         # Protocolo passivo VID 1D57 (Delux M900 Pro 8K, M800 Ultra...)
│   └── compx_nordic.py        # Protocolo ativo/Feature 0x08 0x04 (Redragon Fyzu Pro, Compx/Nordic...)
├── tools/
│   ├── discover_mouse.py      # Lista interfaces HID relevantes no terminal
│   └── mouse_diagnostico.py   # Ferramenta de diagnóstico (pode ser compilada em .exe portátil)
├── Instalar Monitor.bat       # Instalador automático (dependências + autostart + execução)
├── Desinstalar Monitor.bat    # Desinstalador (encerra processo + remove autostart + limpa estado)
├── Iniciar Monitor.vbs        # Inicializador silencioso (sem janela de console)
├── Iniciar Monitor.bat        # Atalho para iniciar
└── Parar Monitor.bat          # Encerra o monitor
```

## Como adicionar um novo mouse ou marca
1. Conecte o mouse/receptor e execute:
   ```powershell
   python tools/mouse_diagnostico.py
   ```
2. Se o mouse usar um protocolo já existente (`DeluxXenta` ou `CompxNordic`), basta adicionar o `PID` (ou `(VID, PID)`) no dicionário do respectivo driver.
3. Se usar um protocolo novo, crie um arquivo em `drivers/meu_driver.py` herdando de `BaseMouseDriver` e registre a classe em `drivers/__init__.py`.
