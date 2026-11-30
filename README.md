# 🤖 Controle-Cabeça

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-2.0+-000000?style=flat-square&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Socket.io](https://img.shields.io/badge/Socket.io-Realtime-010101?style=flat-square&logo=socketdotio&logoColor=white)](https://socket.io/)
[![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-5%20%7C%204%20%7C%203-C51A4A?style=flat-square&logo=raspberrypi&logoColor=white)](https://www.raspberrypi.com/)
[![MakerWorld](https://img.shields.io/badge/MakerWorld-Adaptador%203D-00AE42?style=flat-square)](https://makerworld.com/pt/models/3720292-servo-adapter-hitec-hs-805bb-to-power-hd-lf-20mg)
[![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)

Sistema de controle em tempo real para **cabeça robótica animatrônica** utilizando **Raspberry Pi** e uma interface web cibernética responsiva via **WebSockets**.

---

## 📌 Visão Geral

O projeto permite acionar e sincronizar os movimentos de uma cabeça animatrônica composta por 4 servomotores (pescoço, boca e olhos). Através de uma interface web leve e intuitiva, é possível controlar os ângulos manualmente por sliders ou disparar expressões pré-programadas em tempo real.

```mermaid
flowchart LR
    subgraph Client["📱 Dispositivo / Navegador"]
        UI["Interface Web (index.html)"]
        Sliders["Sliders de Controle"]
        Presets["Ações Rápidas (Expressões)"]
    end

    subgraph Server["🍓 Raspberry Pi (Servidor)"]
        Socket["Flask-SocketIO (Porta 5000)"]
        ThreadManager["Thread Controller & Locks"]
        PWM["RPi.GPIO / PWM (50Hz)"]
    end

    subgraph Hardware["🤖 Cabeça Robótica"]
        S1["Servo 1: Pescoço Pan"]
        S2["Servo 2: Mandíbula"]
        S3["Servo 3: Olhos Pan"]
        S4["Servo 4: Olhos Tilt"]
    end

    UI -->|"WebSocket ('mov')"| Socket
    Socket --> ThreadManager
    ThreadManager -->|Duty Cycle Suave| PWM
    PWM --> S1 & S2 & S3 & S4
```

---

## ✨ Funcionalidades

- **Controle em Tempo Real**: Latência ultrabaixa utilizando WebSockets (`Flask-SocketIO`).
- **Movimentação Suave (Smooth Motion)**: Algoritmo de interpolação angular em threads independentes para evitar solavancos que possam danificar as engrenagens.
- **Proteção por Hardware e Software**:
  - Limites angulares de segurança (`ANGLE_LIMITS`) configurados para impedir que os servos forcem a estrutura mecânica.
  - Bloqueio por `threading.Lock()` individual para evitar sobreposição de comandos por motor.
- **Menu de Expressões Rápidas**:
  - 🗣️ **Falar**: Movimento automático da mandíbula simulando fala.
  - 😲 **Surpresa!**: Abertura total da boca e elevação dos olhos.
  - 🙅 **Dizer Não**: Movimento articulado sincronizado de pescoço e olhos de um lado ao outro.
  - 🎯 **Centralizar**: Retorno imediato de todos os servos para a posição neutra.
- **Modo Hotspot Wi-Fi Autônomo**: Script incluso para criar uma rede Wi-Fi direta, permitindo operar o robô sem necessidade de um roteador externo.
- **Inicialização Automática via Systemd**: Serviço configurado para iniciar o servidor com o boot do sistema.

---

## 🔌 Pinagem e Especificações dos Servos

| Servo | Descrição | Pino GPIO (BCM) | Pino Físico (Header) | Faixa Segura | Ângulo Neutro |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Pescoço Pan** | Rotação horizontal (Esq/Dir) | **GPIO 17** | Pino 11 | `30°` a `150°` | `90°` |
| **Mandíbula** | Abertura da boca | **GPIO 22** | Pino 15 | `81°` a `171°` | `81°` (fechada) |
| **Olho Pan** | Movimento horizontal dos olhos | **GPIO 5** | Pino 29 | `45°` a `135°` | `90°` |
| **Olho Tilt** | Movimento vertical dos olhos | **GPIO 6** | Pino 31 | `60°` a `120°` | `90°` |

> [!WARNING]
> **Alimentação dos Servos**:
> **Nunca** alimente os 4 servos diretamente pela linha de 5V do Raspberry Pi. Os picos de corrente podem queimar a placa ou provocar reboots (brownout). Utilize uma fonte externa de **5V (2A a 5A)** dedicada para os servos e certifique-se de conectar o **GND da fonte externa ao GND do Raspberry Pi** (GND comum).

---

## 🖨️ Modelo 3D — Adaptador de Servomotor

O projeto original da cabeça **InMoov** utiliza o servomotor de escala gigante **Hitec HS-805BB**, atualmente descontinuado. Para viabilizar a montagem utilizando atuadores de porte padrão (*Standard*), como o **Power HD LF-20MG**, foi desenvolvido um adaptador estrutural impresso em 3D:

- **Download no MakerWorld:** [Servo Adapter – Hitec HS-805BB to Power HD LF-20MG](https://makerworld.com/pt/models/3720292-servo-adapter-hitec-hs-805bb-to-power-hd-lf-20mg)

---

## 📁 Estrutura do Repositório

```text
controle-cabeca/
├── app.py                  # Servidor Flask, manipulação GPIO PWM e controle de threads
├── templates/
│   └── index.html          # Interface web com tema cibernético e controles dos servos
├── static/
│   ├── cabeca.png          # Ícone visual da cabeça robótica
│   └── socket.io.min.js    # Biblioteca cliente do Socket.IO
├── head-control.service    # Configuração de serviço para o Systemd
├── start_hotspot.sh        # Script para criação de Access Point Wi-Fi local
├── Makefile                # Script de instalação e desinstalação no sistema
└── README.md               # Esta documentação
```

---

## 🚀 Instalação

### 1. Pré-requisitos do Sistema

Clone o repositório no seu Raspberry Pi:
```bash
git clone [https://github.com/PedroCvel/controle-cabeca.git](https://github.com/PedroCvel/controle-cabeca.git) /home/pi/controle-cabeca
cd /home/pi/controle-cabeca
```

### 2. Dependências Python (Compatível com Raspberry Pi 5)

> [!NOTE]
> No Raspberry Pi 5, o hardware GPIO mudou do chip BCM2835 para o RP1. Por isso, a biblioteca tradicional `RPi.GPIO` deve ser substituída por `rpi-lgpio`.

```bash
# Remova a biblioteca legada se estiver instalada
sudo apt remove python3-rpi.gpio

# Instale os pacotes necessários
pip3 install --break-system-packages Flask flask-socketio rpi-lgpio
```

### 3. Instalação do Serviço no Sistema

Você pode instalar os arquivos no sistema e registrar o serviço systemd usando o `make`:
```bash
make install
```

---

## 🖥️ Execução

### Opção A: Execução Manual (Modo Desenvolvimento)

Para testar ou visualizar mensagens de debug em tempo real:
```bash
python3 app.py
```
Acesse no seu navegador: `http://localhost:5000` (ou `http://<IP_DO_RPI>:5000`).

---

### Opção B: Execução como Serviço em Segundo Plano (Systemd)

Para iniciar o serviço do usuário:
```bash
# Iniciar o serviço
systemctl --user start head-control.service

# Habilitar para iniciar no boot
systemctl --user enable head-control.service

# Verificar status
systemctl --user status head-control.service

# Acompanhar logs em tempo real
journalctl --user -u head-control.service -f
```

---

### Opção C: Modo Hotspot Wi-Fi (Sem Roteador)

Caso deseje conectar o celular ou notebook diretamente à rede do robô:
```bash
chmod +x start_hotspot.sh
sudo ./start_hotspot.sh
```

- **SSID (Rede):** `servo`
- **Senha:** `12345678`
- **Endereço da Interface:** `http://10.42.0.1:5000`

---

## 📡 Protocolo de Comunicação (Socket.IO)

Caso queira integrar outros clientes (como scripts de visão computacional com OpenCV, scripts de voz ou dashboards externos), envie eventos no padrão:

- **Evento:** `mov`
- **Payload (JSON):**
  ```json
  {
    "motor": "pescoco_pan",
    "amnt": 90
  }
  ```
- **Nomes válidos para `motor`:** `pescoco_pan`, `mandibula`, `olho_pan`, `olho_tilt`.
- **Valores para `amnt`:** Inteiro dentro dos limites de segurança de cada motor.

---

## 🛠️ Solução de Problemas (Troubleshooting)

- **Os servos tremem ou não respondem:**
  - Verifique se a fonte externa de 5V possui amperagem suficiente (ao menos 2A).
  - Confirme se o **GND** da fonte externa está conectado ao **GND** do Raspberry Pi.
- **Erro de importação `RPi.GPIO` no Raspberry Pi 5:**
  - Certifique-se de ter instalado o pacote compatível: `pip3 install rpi-lgpio`.
- **Interface web carrega mas não aciona os motores:**
  - Abra o console de desenvolvedor do navegador (F12) e verifique se a conexão WebSocket está ativa.
  - Verifique os logs do servidor no terminal ou via `journalctl --user -u head-control.service -f`.
