import RPi.GPIO as gpio
import time
import threading
from flask import Flask, render_template
from flask_socketio import SocketIO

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

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('mov')
def handle_movement(data):
    motor_name = data['motor']
    angle = data['amnt']
    print(f"Comando recebido: {motor_name} -> {angle}°")
    run_movement(motor_name, angle)

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000)
