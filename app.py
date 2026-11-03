import RPi.GPIO as gpio
import time
import threading
import cv2
import os  # <-- Adicionamos o 'os' aqui!
import os
import glob
import subprocess
import datetime
from gtts import gTTS
from flask import Response
from flask import Flask, render_template
from flask_socketio import SocketIO

is_recording = False
video_writer = None

# Define o nome da pasta e cria-a se não existir
PASTA_VIDEOS = "videos_gravados"
if not os.path.exists(PASTA_VIDEOS):
    os.makedirs(PASTA_VIDEOS)


# ==========================================
# 1. CONFIGURAÇÃO DA INTELIGÊNCIA DO OPENCV
# ==========================================
# Agora ele procura o arquivo na mesma pasta do projeto!
caminho_xml = 'haarcascade_frontalface_default.xml'

face_cascade = cv2.CascadeClassifier(caminho_xml)
is_tracking = False
camera_active = False  # <-- ADICIONE ESTA LINHA

if face_cascade.empty():
    print("❌ ERRO: O arquivo não está na pasta!")
else:
    print("✅ Inteligência de rosto carregada com sucesso!")

HEAD_MOTORS = {
    'pescoco_pan': 17,
    'mandibula': 22,
    'olho_pan': 5,
    'olho_tilt': 6,
}

ANGLE_LIMITS = {
    'pescoco_pan': (30, 150),
    'mandibula': (81, 171),
    'olho_pan': (45, 135),
    'olho_tilt': (60, 120),
}

current_angles = {
    'pescoco_pan': 90,
    'mandibula': 81,
    'olho_pan': 90,
    'olho_tilt': 90
}

gpio.setmode(gpio.BCM)
gpio.setwarnings(False)
pwm_channels = {}

for motor_name, pin in HEAD_MOTORS.items():
    gpio.setup(pin, gpio.OUT)
    pwm = gpio.PWM(pin, 50)
    pwm.start(0)
    pwm_channels[motor_name] = pwm

def angle_to_duty_cycle(angle):
    return (angle / 180) * 10 + 2

def move_servo(motor_name, current_angle, target_angle, step=2):
    pwm = pwm_channels[motor_name]
    total_distance = abs(target_angle - current_angle)
    
    if total_distance == 0:
        return target_angle
    
    delay = 0.005
    if current_angle < target_angle:
        angle_range = range(current_angle, target_angle + 1, step)
    else:
        angle_range = range(current_angle, target_angle - 1, -step)
        
    for angle in angle_range:
        pwm.ChangeDutyCycle(angle_to_duty_cycle(angle))
        time.sleep(delay)
        
    pwm.ChangeDutyCycle(0) 
    return target_angle

motor_locks = {motor_name: threading.Lock() for motor_name in HEAD_MOTORS}


def gerir_limite_videos():
    # Lista todos os ficheiros .avi na pasta de vídeos
    caminho_busca = os.path.join(PASTA_VIDEOS, "*.avi")
    ficheiros = glob.glob(caminho_busca)
    
    # Ordena os ficheiros pela data de modificação (do mais antigo para o mais recente)
    ficheiros.sort(key=os.path.getmtime)
    
    # Se existirem mais de 3 vídeos, remove os excedentes mais antigos
    while len(ficheiros) > 3:
        ficheiro_antigo = ficheiros.pop(0)
        try:
            os.remove(ficheiro_antigo)
            print(f"Vídeo antigo eliminado para libertar espaço: {ficheiro_antigo}")
        except Exception as e:
            print(f"Erro ao tentar eliminar o ficheiro {ficheiro_antigo}: {e}")

            
def falar_em_background(texto, nome_arquivo):
    """Gera o áudio e guarda com um nome específico para não ser sobrescrito"""
    try:
        # Define o caminho completo na pasta do projeto
        caminho_arquivo = f"{nome_arquivo}.mp3"
        
        # Só gera na internet se o arquivo ainda não existir (ótimo para funcionar offline depois!)
        if not os.path.exists(caminho_arquivo):
            tts = gTTS(text=texto, lang='pt')
            tts.save(caminho_arquivo)
            
        # Reproduz o áudio correspondente
        os.system(f"mpg123 {caminho_arquivo}")
    except Exception as e:
        print(f"Erro ao falar: {e}")

def get_angle_and_move(motor_name, target_angle):
    with motor_locks[motor_name]:
        current = current_angles.get(motor_name, 90)
        new_angle = move_servo(motor_name, current, target_angle)
        current_angles[motor_name] = new_angle

def run_movement(motor_name, angle):
    if motor_name not in HEAD_MOTORS:
        return
        
    angle = int(angle)
    min_angle, max_angle = ANGLE_LIMITS[motor_name]
    angle = max(min_angle, min(max_angle, angle))
    
    thread = threading.Thread(target=get_angle_and_move, args=(motor_name, angle))
    thread.start()

app = Flask(__name__)
app.config['SECRET_KEY'] = 'segredo123'
socketio = SocketIO(app, cors_allowed_origins="*")



def generate_frames():
    # Adicione as variáveis de gravação aqui nas globais
    global is_tracking, camera_active, is_recording, video_writer
    
    # Se a câmera estiver desligada no sistema, nem tenta abrir
    if not camera_active:
        return

    camera = cv2.VideoCapture(0) 
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    # Como você rotacionou 90 graus depois, o centro X da tela muda de 640 para 480
    centro_tela_x = 480 // 2
    zona_morta = 60  
    
    try:
        # O loop agora só roda enquanto a câmera estiver ativa
        while camera_active:
            success, frame = camera.read()
            if not success:
                break
                
            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(40, 40))
            
            if len(faces) > 0:
                (x, y, w, h) = faces[0]
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                
                if is_tracking:
                    centro_rosto_x = x + (w // 2)
                    erro = centro_tela_x - centro_rosto_x
                    
                    if abs(erro) > zona_morta:
                        angulo_atual = current_angles.get('pescoco_pan', 90)
                        passo = 2
                        
                        if erro > 0:
                            novo_angulo = angulo_atual - passo
                        else:
                            novo_angulo = angulo_atual + passo
                        
                        # Trava de segurança para não quebrar a peça 3D
                        min_angle, max_angle = ANGLE_LIMITS['pescoco_pan']
                        novo_angulo = max(min_angle, min(max_angle, novo_angulo))
                        
                        # Só envia o comando se precisar sair do lugar (evita zumbido)
                        if novo_angulo != angulo_atual:
                            print(f"Rosto detectado! Erro: {erro} | Mandando pescoço para: {novo_angulo}°")
                            run_movement('pescoco_pan', novo_angulo)
            
            # --- LÓGICA DE GRAVAÇÃO SOB DEMANDA ---
            if is_recording:
                if video_writer is None:
                    # Gera o nome do ficheiro e guarda dentro da PASTA_VIDEOS
                    nome_ficheiro = f"gravacao_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.avi"
                    caminho_completo = os.path.join(PASTA_VIDEOS, nome_ficheiro)
                    
                    fourcc = cv2.VideoWriter_fourcc(*'XVID')
                    # Usa o tamanho real do frame atual (importante por causa da rotação)
                    altura, largura = frame.shape[:2]
                    video_writer = cv2.VideoWriter(caminho_completo, fourcc, 10.0, (largura, altura))
                
                # Salva o frame atual no vídeo
                video_writer.write(frame)
            else:
                if video_writer is not None:
                    # Fecha o ficheiro quando o utilizador clica em parar
                    video_writer.release()
                    video_writer = None
                    print("Gravação concluída pelo botão.")
                    
                    # Chama a função que apaga os vídeos velhos se passar de 3
                    gerir_limite_videos()
            # ---------------------------------------
            
            ret, buffer = cv2.imencode('.jpg', frame)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            
            # A pausa para não fritar o processador!
            time.sleep(0.1)
            
    finally:
        # Garante que o vídeo é salvo corretamente caso a câmara seja desligada bruscamente
        if video_writer is not None:
            video_writer.release()
            gerir_limite_videos()
            
        # Quando a variável vira False, o Python corta a conexão física com a USB
        camera.release()
        print("Câmera liberada pelo sistema e placa esfriando.")

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('mov')
def handle_movement(data):
    motor_name = data['motor']
    angle = data['amnt']
    print(f"Comando recebido: {motor_name} -> {angle}°")
    run_movement(motor_name, angle)

    

@socketio.on('toggle_tracking')
def handle_tracking(data):
    global is_tracking
    is_tracking = data.get('estado', False)
    print(f"\n---> MODO VIGIA: {'LIGADO' if is_tracking else 'DESLIGADO'} <---\n")


@socketio.on('toggle_camera')
def handle_camera(data):
    global camera_active, is_tracking
    camera_active = data.get('estado', False)
    
    # Se desligar a câmera, desliga o rastreio por segurança
    if not camera_active:
        is_tracking = False 
        
    print(f"\n---> CÂMERA: {'LIGADA' if camera_active else 'DESLIGADA'} <---\n")



#@socketio.on('falar_frase')
#def handle_falar(data):
   # acao = data.get('acao')
    
   # if acao == 'nao':
    #    texto = "Não"
   #     nome_arquivo = "audio_nao"      # Ficará guardado como audio_nao.mp3
   # elif acao == 'hello_world':
    #    texto = "Oi, eu sou o Pierrê"
   #     nome_arquivo = "audio_pierrê"   # Ficará guardado como audio_pierrê.mp3
  #  else:
  #      texto = "Comando não reconhecido"
 #       nome_arquivo = "audio_outro"
        
   # print(f"Robô vai falar: {texto}")
   # threading.Thread(target=falar_em_background, args=(texto, nome_arquivo)).start()

@socketio.on('falar_frase')
def handle_falar(data):
    acao = data.get('acao')
    
    if acao == 'nao':
        texto = "Não"
        nome_arquivo = "audio_nao_ok.wav" # Se tiver um arquivo de "não", mude o nome aqui
    elif acao == 'hello_world':
        texto = "Oi, eu sou o Pierrê"
        nome_arquivo = "audio_limpo_ok.wav"  # O nosso WAV pronto para usar!
    else:
        texto = "Comando não reconhecido"
        nome_arquivo = None
        
    print(f"Robô vai falar: {texto} Comando recebido: {acao}")
    
    # Se existir um arquivo de áudio para a ação, toca diretamente no ALSA em background!
    if nome_arquivo:
        subprocess.Popen(["aplay", "-D", "plughw:2,0", nome_arquivo])


if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)
