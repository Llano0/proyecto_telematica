# Proyecto Integrador — Internet: Arquitectura y Protocolos
**Universidad EAFIT 2025-2**

Despliegue de una aplicación web con balanceador de carga, dos servidores web (inglés/español), base de datos PostgreSQL y sistema de estadísticas por correo, todo orquestado con Docker en AWS.

---

## Arquitectura

```
Internet
   │
   ▼
[DNS] ──► [NGINX - Balanceador / Proxy Inverso] (puerto 80/443)
               │              │
               ▼              ▼
          [Web Server 1]  [Web Server 2]
           (Inglés)        (Español)
               │              │
               └──────┬───────┘
                      ▼
              [PostgreSQL DB]

[Stats App] ──► envía correo con gráficas al administrador
```

**4 máquinas virtuales EC2 en AWS:**

| VM | Contenido |
|----|-----------|
| SW1 | NGINX (balanceador + proxy inverso) |
| SW2 | Web Server 1 — App en inglés |
| SW3 | Web Server 2 — App en español |
| SW4 | PostgreSQL — Base de datos + Stats App |

---

## Requisitos previos en cada VM

Conéctate a cada instancia EC2 por SSH y ejecuta:

```bash
# Actualizar el sistema
sudo apt update && sudo apt upgrade -y

# Instalar Docker
sudo apt install -y docker.io docker-compose-plugin

# Agregar tu usuario al grupo docker (para no usar sudo siempre)
sudo usermod -aG docker $USER
newgrp docker

# Verificar instalación
docker --version
docker compose version
```

---

## Estructura de archivos del proyecto

```
proyecto/
├── web_server_1/          ← App en INGLÉS
│   ├── app.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── templates/
│       └── index.html
├── web_server_2/          ← App en ESPAÑOL
│   ├── app.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── templates/
│       └── index.html
├── stats_app/             ← App de estadísticas + correo
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── nginx/
│   ├── nginx.conf
│   ├── certs/             ← Certificados SSL (ver paso 4)
│   │   ├── cert.pem
│   │   └── key.pem
│   └── Dockerfile
├── init.sql               ← Script de creación de tabla en BD
└── docker-compose.yml
```

---

## Paso 1 — Subir los archivos a AWS

Desde tu máquina local, copia el proyecto a cada VM con `scp`:

```bash
# Ejemplo para SW1 (balanceador)
scp -i tu-clave.pem -r ./proyecto ubuntu@IP_SW1:~/proyecto

# Para SW2 (web1)
scp -i tu-clave.pem -r ./proyecto ubuntu@IP_SW2:~/proyecto

# Para SW3 (web2)
scp -i tu-clave.pem -r ./proyecto ubuntu@IP_SW3:~/proyecto

# Para SW4 (BD + stats)
scp -i tu-clave.pem -r ./proyecto ubuntu@IP_SW4:~/proyecto
```

> **Alternativa:** Clona el repositorio de GitHub directamente en cada VM:
> ```bash
> git clone https://github.com/tu-usuario/tu-repo.git proyecto
> ```

---

## Paso 2 — Configurar variables de entorno

Antes de levantar los servicios, edita el archivo `docker-compose.yml` en **SW4** y reemplaza los valores del servicio `stats`:

```yaml
stats:
  environment:
    DB_HOST:    db
    EMAIL_USER: tu_correo@gmail.com      # ← tu correo Gmail
    EMAIL_PASS: xxxx xxxx xxxx xxxx      # ← contraseña de aplicación Gmail
```

### Cómo obtener la contraseña de aplicación de Gmail:
1. Ve a [myaccount.google.com](https://myaccount.google.com)
2. Seguridad → Verificación en 2 pasos (actívala si no está)
3. Seguridad → Contraseñas de aplicaciones
4. Crea una nueva para "Correo / Windows"
5. Copia los 16 caracteres que te da

---

## Paso 3 — Generar certificado SSL

Conéctate a **SW1** (el balanceador) y ejecuta:

```bash
cd ~/proyecto
mkdir -p nginx/certs

# Opción A: Certificado autofirmado (para pruebas)
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/certs/key.pem \
  -out nginx/certs/cert.pem \
  -subj "/CN=tu-dominio.com"
```

```bash
# Opción B: Certificado real con Let's Encrypt (para producción)
sudo apt install -y certbot
sudo certbot certonly --standalone -d tu-dominio.com

# Copiar los certificados generados
sudo cp /etc/letsencrypt/live/tu-dominio.com/fullchain.pem nginx/certs/cert.pem
sudo cp /etc/letsencrypt/live/tu-dominio.com/privkey.pem nginx/certs/key.pem
```

---

## Paso 4 — Configurar el nginx.conf con la IP real de los servidores

En **SW1**, edita `nginx/nginx.conf` y reemplaza `web1` y `web2` con las IPs privadas de SW2 y SW3:

```nginx
events {}

http {
    upstream servidores_web {
        server IP_PRIVADA_SW2:5000;
        server IP_PRIVADA_SW3:5000;
    }

    server {
        listen 80;
        return 301 https://$host$request_uri;
    }

    server {
        listen 443 ssl;
        ssl_certificate     /etc/nginx/certs/cert.pem;
        ssl_certificate_key /etc/nginx/certs/key.pem;

        location / {
            proxy_pass         http://servidores_web;
            proxy_set_header   Host $host;
            proxy_set_header   X-Real-IP $remote_addr;
        }
    }
}
```

> Las IPs privadas de cada VM las encuentras en la consola de AWS → EC2 → tu instancia → "Private IPv4 address".

---

## Paso 5 — Desplegar cada VM

### SW4 — Base de datos + Stats (arrancar primero)

```bash
ssh -i tu-clave.pem ubuntu@IP_SW4
cd ~/proyecto
docker compose up -d db stats
```

Verifica que la BD esté corriendo:
```bash
docker compose logs db
# Debes ver: "database system is ready to accept connections"
```

---

### SW2 — Web Server 1 (inglés)

```bash
ssh -i tu-clave.pem ubuntu@IP_SW2
cd ~/proyecto
docker compose up -d web1
```

Verifica:
```bash
docker compose logs web1
# Debes ver: "Running on http://0.0.0.0:5000"
```

Prueba directa (desde SW2):
```bash
curl http://localhost:5000
# Debe retornar HTML con el formulario en inglés
```

---

### SW3 — Web Server 2 (español)

```bash
ssh -i tu-clave.pem ubuntu@IP_SW3
cd ~/proyecto
docker compose up -d web2
```

Verifica:
```bash
docker compose logs web2
# Debes ver: "Running on http://0.0.0.0:5000"
```

---

### SW1 — NGINX Balanceador (arrancar de último)

```bash
ssh -i tu-clave.pem ubuntu@IP_SW1
cd ~/proyecto
docker compose up -d nginx
```

Verifica:
```bash
docker compose logs nginx
# NO debe aparecer ningún error [emerg]
```

---

## Paso 6 — Configurar el dominio (DNS)

1. Registra un dominio gratuito en [freenom.com](https://freenom.com) o [duckdns.org](https://duckdns.org)
2. Crea un **registro tipo A** que apunte a la **IP pública de SW1** (el balanceador)

```
Nombre:  tu-dominio.com
Tipo:    A
Valor:   IP_PUBLICA_SW1
TTL:     300
```

3. Espera 5-10 minutos y verifica con:
```bash
nslookup tu-dominio.com
# Debe retornar la IP pública de SW1
```

---

## Paso 7 — Configurar Security Groups en AWS

En la consola de AWS, asegúrate de que los Security Groups permitan el tráfico necesario:

| VM | Puerto | Protocolo | Origen |
|----|--------|-----------|--------|
| SW1 (NGINX) | 80 | TCP | 0.0.0.0/0 |
| SW1 (NGINX) | 443 | TCP | 0.0.0.0/0 |
| SW2 (web1) | 5000 | TCP | IP privada SW1 |
| SW3 (web2) | 5000 | TCP | IP privada SW1 |
| SW4 (DB) | 5432 | TCP | IPs privadas SW2, SW3, SW4 |
| SW4 (Stats) | 6001 | TCP | 0.0.0.0/0 |
| Todas | 22 | TCP | Tu IP (para SSH) |

---

## Paso 8 — Verificar que todo funciona

### Prueba del balanceador (round robin)
Abre el navegador y entra a `https://tu-dominio.com` varias veces. Debe alternar entre la página en inglés (web1) y la página en español (web2).

### Prueba de registro
Llena el formulario con un nombre, una comuna y una carrera. Verifica que los datos se guarden en la BD:

```bash
# En SW4
docker exec -it proyecto-db-1 psql -U admin -d proyecto -c "SELECT * FROM registros;"
```

### Prueba del envío de estadísticas
```bash
curl -X POST https://tu-dominio.com:6001/enviar
# O desde el navegador: https://tu-dominio.com:6001/enviar
```

Debe llegar un correo a `ialondonoo@eafit.edu.co` con las gráficas adjuntas.

---

## Comandos útiles

```bash
# Ver todos los contenedores corriendo
docker compose ps

# Ver logs en tiempo real
docker compose logs -f

# Ver logs de un servicio específico
docker compose logs -f nginx
docker compose logs -f web1
docker compose logs -f db

# Reiniciar un servicio
docker compose restart nginx

# Detener todo
docker compose down

# Detener y borrar volúmenes (¡borra la BD!)
docker compose down -v

# Reconstruir y levantar
docker compose up --build -d
```

---

## Solución de problemas comunes

### NGINX: "host not found in upstream"
- Verifica que web1 y web2 estén corriendo antes de levantar NGINX
- Confirma que las IPs en `nginx.conf` son correctas
- Revisa que los Security Groups permiten tráfico en el puerto 5000

### Web server: "could not connect to server" (error de BD)
- Verifica que SW4 está corriendo: `docker compose logs db`
- Confirma que `DB_HOST` en el `docker-compose.yml` tiene la IP correcta de SW4
- Asegúrate de que el Security Group de SW4 permite el puerto 5432

### Correo no llega
- Verifica que `EMAIL_USER` y `EMAIL_PASS` están correctos en `docker-compose.yml`
- Confirma que la verificación en 2 pasos de Gmail está activa
- Revisa la carpeta de spam del destinatario

### ERR_UNSAFE_PORT en el navegador
- El puerto 6001 puede estar bloqueado por algunos navegadores
- Usa `curl -X POST http://IP_SW4:6001/enviar` desde la terminal

---

## Integrantes del grupo

| Nombre | Responsabilidad |
|--------|----------------|
| [Nombre 1] | Infraestructura AWS, VMs, redes |
| [Nombre 2] | Aplicaciones web, BD, NGINX, Stats |

---

*Universidad EAFIT — Departamento de Informática y Sistemas — 2025-2*