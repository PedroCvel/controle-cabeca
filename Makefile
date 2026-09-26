install:
	mkdir -p /home/pi/controle-cabeca
	cp -r * /home/pi/controle-cabeca
	cp head-control.service /etc/systemd/user/

uninstall:
	rm -rf /home/pi/controle-cabeca
	rm /etc/systemd/user/head-control.service
