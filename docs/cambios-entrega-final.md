# Cambios desde a entrega intermedia

Este documento resume o que cambiou en QueroCan entre a entrega intermedia
(**29/10/2026**) e a entrega final. Cada apartado indica os ficheiros principais
onde se pode ver o cambio.

## 1. Revisión de código: redireccións seguras

Moitos formularios levan un campo oculto «volver» (ou «next») para regresar á páxina
de orixe. Catro vistas redirixían a ese valor sen comprobalo. Non era explotable
directamente, porque son peticións POST con CSRF, pero non era coherente co resto.

- Novo helper `destino_seguro` en `querocan/redireccions.py`. Só acepta destinos deste
  mesmo sitio e, en HTTPS, só ligazóns HTTPS. Isto evita as redireccións abertas.
- Úsano agora todas as redireccións con «volver» ou «next»: contas, test de
  compatibilidade, solicitudes da adoptante e da protectora e panel do superadmin.
- Probas en `querocan/tests/test_redireccions.py`.

## 2. Peche automático das solicitudes abertas

Antes, se unha protectora retiraba un can, as súas solicitudes pendentes quedaban
abertas para sempre. Se se desactivaba ou rexeitaba unha protectora pasaba o mesmo, e
unha solicitude aceptada mesmo se podía completar.

- Dúas transicións novas na máquina de estados (`adopcions/estados.py`):
  - `retirar_can`: o can pasa a «retirado» e as súas solicitudes activas, a «cancelada».
  - `pechar_protectora`: cancela as solicitudes activas de todos os cans da protectora.
    Ademais, devolve os cans reservados a «dispoñible», para que non queden bloqueados
    se a protectora se reactiva.
- Cada persoa afectada recibe un **correo** (`adopcions/correos.py`).
- As vistas da protectora e do panel do superadmin chaman a estas funcións dentro dunha
  transacción.

## 3. Accesibilidade (WCAG 2.2 AA)

- **Deck:** os atallos de teclado só funcionan co foco dentro do deck. Antes, premer →
  cunha ligazón enfocada enviaba unha solicitude. A tarxeta de enriba é enfocable, o foco
  non se perde ao decidir e un aviso indica cal é o seguinte can.
- **Formularios:** os lectores de pantalla len os erros e as axudas dos campos
  (`aria-describedby`).
- **Foco visible** sobre os fondos escuros da portada.
- **Texto sen cortar a 320 px** de ancho nos testemuños.
- **Botóns co nome do can:** «Adoptar», «Apadriñar», favoritos e «Ver ficha» inclúen o
  nome do can no seu nome accesible.

## 4. Cookie propia para o aviso de cookies

Ademais das cookies de Django (`sessionid` e `csrftoken`), a web usa unha cookie propia,
`querocan_aviso_cookies`, para lembrar que a persoa xa leu o aviso.

- `querocan/cookies.py`: a vista créaa con `set_cookie`, con `httponly` e `SameSite=Lax`,
  e só por HTTPS en produción. Dura un ano.
- Lese en cada petición con `request.COOKIES` (`querocan/contexto.py`) para decidir se se
  amosa o aviso. Funciona sen JavaScript.
- A páxina de privacidade describe as tres cookies.
- Probas en `querocan/tests/test_cookies.py`.

## 5. Cifrado dos datos sensibles do contrato

O NIF, o enderezo, o teléfono e o texto final do contrato aceptado gárdanse **cifrados**
na base de datos. O texto final cífrase porque inclúe eses mesmos datos.

- `querocan/cifrado.py`: campo `CampoCifrado`, que cifra ao gardar e descifra ao ler. Usa
  Fernet, da libraría `cryptography` (AES-128 con autenticación HMAC-SHA256): un valor
  manipulado na base de datos non se pode descifrar.
- A clave lese de `DJANGO_CLAVE_CIFRADO` (ver `.env.exemplo`) ou, se está baleira,
  derívase da `SECRET_KEY`.
- A migración `adopcions/migrations/0003_cifrar_datos_contrato.py` cifra tamén os
  contratos que xa existían.
- O hash SHA-256 do contrato segue calculándose sobre o texto en claro, así que segue
  servindo para demostrar que non se modificou.
- Os contrasinais non se cifran: Django garda só un hash PBKDF2-SHA256 con sal.
- Probas en `querocan/tests/test_cifrado.py` e `adopcions/tests/test_fluxo.py`.

## 6. Modelo relacional

[`docs/modelo-relacional.md`](modelo-relacional.md) contén:

- o diagrama entidade-relación, xerado a partir dos modelos reais;
- unha táboa coas relacións, as cardinalidades e que pasa ao borrar;
- as táboas propias de Django;
- as medidas de seguridade dos datos.

Hai unha versión en imaxe para a memoria: [`docs/modelo-relacional.png`](modelo-relacional.png).

## 7. Guía de despregue nun VPS

[`docs/despregue-vps.md`](despregue-vps.md) explica paso a paso como publicar a demo nun
servidor propio con HTTPS. Está pensada para un VPS de Raiola Networks (plan Cloud 2),
pero vale para calquera servidor con Debian 12 ou Ubuntu 24.04. Inclúe a opción dun
subdominio gratuíto con No-IP.

## Outros cambios

- Engadiuse a dependencia `cryptography` en `requirements.txt`. Hai que reconstruír a
  imaxe de Docker (`docker compose up --build -d`) e aplicar as migracións
  (`docker compose exec web python manage.py migrate`).
- Aplicouse `ruff format` a todo o proxecto.
