# Despregue nun VPS (Raiola Networks, plan VPS Cloud 2)

Guía paso a paso para publicar a demo de QueroCan nun servidor propio con HTTPS.
Está pensada para o plan **VPS Cloud 2** de Raiola Networks: 2 núcleos, 2 GB de RAM,
40 GB NVMe e sen administrar. Vale para calquera VPS con Debian 12 ou Ubuntu 24.04.

Ao rematar teremos:

```
Internet ──443/80──▶ Caddy (HTTPS automático, fotos) ──▶ Gunicorn + Django ──▶ MySQL
                                                       tarefas (caducidade cada hora)
```

Todo corre en Docker. Desde fóra só están abertos os portos 22 (SSH), 80 e 443.

---

## 0. Antes de empezar

- **Ao contratar:** escolle **Debian 12** (ou Ubuntu 24.04) e **sen panel de control**.
  O panel (cPanel, Plesk) ocuparía os portos 80 e 443, que necesita Caddy.
- **Dominio:** crea no teu provedor de dominios un rexistro **A** que apunte á IP do
  VPS (por exemplo, `querocan.exemplo.gal → 203.0.113.10`). Comproba que xa resolve
  antes do paso 7, porque Caddy necesítao para pedir o certificado:

  ```bash
  dig +short querocan.exemplo.gal
  ```

  **Subdominio gratuíto con No-IP** (por exemplo `querocan.ddns.net`): crea unha conta en
  noip.com e vai a *Dynamic DNS → Hostnames → Create Hostname*. Escribe o nome, escolle o
  dominio (`ddns.net`) e pon a IP do VPS. **Na conta gratuíta hai que confirmar o nome
  cada 30 días** (chega un correo). Se non se confirma, o nome dáse de baixa e a web
  deixa de verse. Pon un recordatorio mensual, sobre todo antes da presentación.

Nesta guía úsase `querocan.exemplo.gal` e o usuario `querocan`. Cámbiaos polos teus
(por exemplo, `querocan.ddns.net`).

## 1. Primeira entrada e usuario propio

Raiola envía por correo a IP e o contrasinal de `root`. Desde o teu ordenador:

```bash
ssh root@IP_DO_VPS
```

Xa no servidor, actualiza o sistema e crea un usuario para traballar:

```bash
apt update && apt upgrade -y
```

```bash
adduser querocan
```

```bash
usermod -aG sudo querocan
```

Desde o **teu ordenador**, copia a túa chave SSH ao novo usuario (se non tes chave,
créaa antes con `ssh-keygen -t ed25519`):

```bash
ssh-copy-id querocan@IP_DO_VPS
```

Comproba que entras **sen contrasinal** (`ssh querocan@IP_DO_VPS`). Só entón desactiva
a entrada de `root` e a entrada con contrasinal:

```bash
sudo sed -i -E 's/^#?PermitRootLogin .*/PermitRootLogin no/; s/^#?PasswordAuthentication .*/PasswordAuthentication no/' /etc/ssh/sshd_config
```

```bash
sudo systemctl restart ssh
```

> Non peches a sesión actual ata comprobar nunha terminal nova que segues podendo entrar.

## 2. Firewall e actualizacións automáticas

```bash
sudo apt install -y ufw unattended-upgrades git
```

```bash
sudo ufw allow OpenSSH && sudo ufw allow 80/tcp && sudo ufw allow 443/tcp && sudo ufw enable
```

```bash
sudo dpkg-reconfigure -plow unattended-upgrades
```

> **Importante:** Docker salta as regras de `ufw` para os portos que publica. Por iso no
> `.env` poñemos `PORTO_WEB=127.0.0.1:8000`: así Django só é accesible desde o propio
> servidor (Caddy), nunca directamente desde Internet. MySQL non publica ningún porto.

## 3. Memoria de intercambio (swap)

Con 2 GB de RAM vai ben, pero a primeira construción da imaxe (compilar `mysqlclient`)
ten picos. Uns 2 GB de swap evitan que o sistema mate procesos:

```bash
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
```

```bash
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

```bash
echo 'vm.swappiness=10' | sudo tee /etc/sysctl.d/99-swappiness.conf && sudo sysctl --system
```

Comproba con `free -h`.

## 4. Instalar Docker

Desde o repositorio oficial de Docker (instrucións para Debian; en Ubuntu cambia
`debian` por `ubuntu` nos dous enderezos):

```bash
sudo install -m 0755 -d /etc/apt/keyrings && sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc && sudo chmod a+r /etc/apt/keyrings/docker.asc
```

```bash
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
```

```bash
sudo apt update && sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

Permite ao teu usuario usar Docker sen `sudo` (sae e volve entrar por SSH despois):

```bash
sudo usermod -aG docker querocan
```

Comproba con `docker compose version`.

## 5. Descargar o proxecto

```bash
cd ~ && git clone https://github.com/EmiliaPR/querocan.git && cd querocan
```

## 6. Configurar o `.env`

```bash
cp .env.exemplo .env
```

Xera unha clave secreta e dous contrasinais para MySQL:

```bash
python3 -c 'import secrets; print(secrets.token_urlsafe(50)); print(secrets.token_urlsafe(24)); print(secrets.token_urlsafe(24))'
```

Edita o ficheiro (`nano .env`) e cambia estas liñas:

```ini
DJANGO_SECRET_KEY=<a primeira clave xerada>
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=querocan.exemplo.gal
PORTO_WEB=127.0.0.1:8000
SITIO_URL=https://querocan.exemplo.gal

MYSQL_PASSWORD=<a segunda clave>
MYSQL_ROOT_PASSWORD=<a terceira clave>

DOMINIO=querocan.exemplo.gal

# Resultado de «id -u» e «id -g» (normalmente 1000)
UID_LOCAL=1000
GID_LOCAL=1000
```

Protexe o ficheiro, que ten segredos:

```bash
chmod 600 .env
```

> Os contrasinais de MySQL só se aplican **a primeira vez** que se crea a base de datos.
> Se os cambias despois, terás que cambialos tamén dentro de MySQL.

**Correo (opcional):** co valor por defecto, os correos só saen no rexistro
(`docker compose logs web`). Para envialos de verdade, enche `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`,
`EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` e `DEFAULT_FROM_EMAIL` cos datos
dunha conta SMTP.

## 7. Arrancar

```bash
docker compose -f compose.yaml -f compose.prod.yaml up --build -d
```

A primeira vez tarda uns minutos (constrúe a imaxe). Este comando xa aplica as migracións,
recolle os estáticos e arranca Gunicorn. Caddy pide o certificado HTTPS só.

Carga os datos de demostración (opcional) e crea a túa conta de superadmin:

```bash
docker compose exec web python manage.py cargar_demo
```

```bash
docker compose exec web python manage.py createsuperuser
```

Abre `https://querocan.exemplo.gal`.

### Comprobacións

```bash
docker compose ps                                     # todos os servizos «running»/«healthy»
docker compose logs -f caddy                          # debe dicir que obtivo o certificado
docker compose exec web python manage.py check --deploy
free -h                                               # memoria usada
```

## 8. Actualizar a web tras novos cambios

```bash
cd ~/querocan && git pull && docker compose -f compose.yaml -f compose.prod.yaml up --build -d
```

As migracións e os estáticos aplícanse sos ao arrancar `web`. De vez en cando libera
espazo de imaxes vellas:

```bash
docker image prune -f
```

## 9. Copias de seguridade

As copias que fai Raiola son de todo o servidor. Convén ter tamén unha copia propia
da base de datos e das fotos subidas, que se poden restaurar soas.

Crea o script `~/copia-querocan.sh`:

```bash
#!/bin/sh
# Copia diaria da base de datos e das fotos de QueroCan. Garda as últimas 14.
set -e
cd "$HOME/querocan"
DESTINO="$HOME/copias"
DATA=$(date +%F)
mkdir -p "$DESTINO"
docker compose exec -T db sh -c 'mysqldump -u root -p"$MYSQL_ROOT_PASSWORD" --single-transaction "$MYSQL_DATABASE"' \
  | gzip > "$DESTINO/bd-$DATA.sql.gz"
tar czf "$DESTINO/media-$DATA.tar.gz" media
find "$DESTINO" -type f -mtime +14 -delete
```

```bash
chmod +x ~/copia-querocan.sh
```

Prógramao cada noite ás 3:30 (`crontab -e` e engade esta liña):

```
30 3 * * * $HOME/copia-querocan.sh >> $HOME/copias/rexistro.log 2>&1
```

Descarga de cando en vez as copias ao teu ordenador:

```bash
scp -r querocan@IP_DO_VPS:copias ./copias-querocan
```

**Restaurar** a base de datos dunha copia:

```bash
gunzip -c ~/copias/bd-AAAA-MM-DD.sql.gz | docker compose exec -T db sh -c 'mysql -u root -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"'
```

## 10. Problemas habituais

| Síntoma | Causa probable e solución |
|---|---|
| Caddy non consegue o certificado | O dominio aínda non apunta á IP, ou os portos 80/443 están pechados. Revisa `dig +short` e `sudo ufw status`. |
| «Bad Request (400)» | O dominio non está en `DJANGO_ALLOWED_HOSTS`. Corríxeo e volve executar o paso 7. |
| Erro CSRF ao enviar formularios | `DJANGO_ALLOWED_HOSTS` debe ter exactamente o mesmo dominio que se usa no navegador. |
| A web cae ou dá 502 de cando en vez | Falta memoria: mira `free -h` e `docker stats`. Comproba que o swap está activo. |
| Os ficheiros novos son de `root` | `UID_LOCAL`/`GID_LOCAL` do `.env` non coinciden con `id -u`/`id -g`. |
| `collectstatic` falla por permisos | A carpeta `staticfiles/` foi creada por `root`: `sudo chown -R querocan: ~/querocan`. |
