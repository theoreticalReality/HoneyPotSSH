se instaleaza docker pe PC, apoi la prima rulare se porneste cu

- docker compose up --build

la rularile urmatoare se poate folosi docker compose up/down si docker compose start/stop

din alt terminal, ca sa se poate accesa honeypot-ul:

- ssh -p 6023 un_nume_oarecare@adresa_ip

adresa ip este localhost sau 127.0.0.1 daca este rulat local, si ca sa fie vazut si in retea:
- se gaseste adresa ip cu ip -4 addr
- se modifica in docker-compose.yml la portul 6023
- se foloseste adresa ip gasita la wlo1

utilizatorii capcana care functioneaza momentan sunt:
- root cu parola root
- admin cu parola admin
- root cu parola 123456
