docker build -t honeypot .
mkdir -p data
docker run --rm -it -p 127.0.0.1:5000:6023 -e DATA_DIR=/data -v "$PWD/data:/data" honeypot

din alt terminal:
ssh -p 5000 root@localhost

127.0.0.1:5000:6023 face honeypot-ul accesibil doar de pe calculatorul curent. Pentru rulare din rețeaua laboratorului, se poate scoate 127.0.0.1:, dar fara al expune pe internet.
Folderul data/ păstrează logs.json și host_rsa între rulări, deci nu mai apare avertismentul cu cheia schimbată.
-u din CMD face ca print-urile să apară imediat în docker logs.
Este posibil ca docker sa ceara sudo.