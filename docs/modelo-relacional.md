# Modelo relacional da base de datos

A base de datos é **MySQL 8.4** (codificación `utf8mb4`). Non se escribe SQL á man: as
táboas créanse a partir dos modelos de Django (`*/models.py`) coas migracións
(`python manage.py migrate`). Este documento describe o esquema resultante.

Convencións:

- Cada táboa chámase `app_modelo` (por exemplo, `animais_can`).
- A clave primaria é `id` (`BIGINT` autoincremental), agás en `compatibilidade_concello`, onde é o código INE.
- **PK** = clave primaria · **FK** = clave foránea · **UQ** = valor único.
- Os campos coa nota «cifrado» gárdanse **cifrados** (ver `querocan/cifrado.py`).

## Diagrama entidade-relación

```mermaid
erDiagram
    contas_usuario ||--o| contas_protectora : "é (rol protectora)"
    contas_usuario ||--o| contas_perfiladoptante : "ten (rol adoptante)"
    compatibilidade_concello ||--o{ contas_protectora : "localiza"
    compatibilidade_concello |o--o{ contas_perfiladoptante : "localiza"

    contas_protectora ||--o{ animais_can : "publica"
    animais_can ||--o{ animais_fotocan : "ten"

    contas_usuario ||--o{ adopcions_solicitude : "solicita"
    animais_can ||--o{ adopcions_solicitude : "recibe"
    adopcions_solicitude ||--o{ adopcions_historialsolicitude : "rexistra"
    contas_usuario |o--o{ adopcions_historialsolicitude : "fai o cambio"
    contas_usuario ||--o{ adopcions_descarte : "descarta"
    animais_can ||--o{ adopcions_descarte : "é descartado"

    adopcions_solicitude ||--o| adopcions_aceptacioncontrato : "remata en"
    adopcions_modelocontrato ||--o{ adopcions_aceptacioncontrato : "versión aceptada"

    contas_usuario {
        bigint id PK
        varchar email UK "entrada na web"
        varchar password "hash PBKDF2"
        varchar nome
        varchar rol "adoptante | protectora | superadmin"
        bool is_active
        bool is_superuser
        datetime date_joined
        datetime last_login
    }
    contas_protectora {
        bigint id PK
        bigint usuario_id FK,UK
        int concello_id FK
        varchar nome
        varchar cif UK
        varchar enderezo
        varchar telefono
        varchar email_contacto
        varchar web
        text descricion
        varchar estado "pendente | activa | rexeitada | desactivada"
        datetime data_alta
        datetime data_validacion
    }
    contas_perfiladoptante {
        bigint id PK
        bigint usuario_id FK,UK
        int concello_id FK "opcional"
        varchar vivenda
        varchar tamano
        varchar horas_so
        bool ten_nenos
        varchar outros_animais
        varchar actividade
        bool experiencia
        float latitude
        float lonxitude
        datetime data_actualizacion
    }
    compatibilidade_concello {
        int codigo_ine PK
        varchar nome
        varchar provincia
        float latitude
        float lonxitude
    }
    animais_can {
        bigint id PK
        bigint protectora_id FK
        varchar estado "disponible | reservado | adoptado | retirado"
        varchar nome
        varchar sexo
        date data_nacemento
        varchar tamano
        decimal peso_kg
        varchar raza
        varchar etiquetas
        text descricion
        bool urxente
        bool vacinado
        bool desparasitado
        bool microchip
        bool esterilizado
        varchar espazo
        varchar tolerancia_soidade
        varchar convive_nenos
        varchar convive_cans
        varchar convive_gatos
        varchar enerxia
        bool require_experiencia
        datetime data_publicacion
        datetime data_actualizacion
    }
    animais_fotocan {
        bigint id PK
        bigint can_id FK
        varchar imaxe "ruta do ficheiro en media/"
        bool principal
        smallint orde
    }
    adopcions_solicitude {
        bigint id PK
        bigint adoptante_id FK
        bigint can_id FK
        varchar estado "pendente | en_espera | aceptada | completada | rexeitada | cancelada | caducada"
        smallint porcentaxe "compatibilidade no momento de solicitar"
        datetime data_creacion
        datetime data_aceptacion
        datetime data_checklist
        datetime data_peche
    }
    adopcions_historialsolicitude {
        bigint id PK
        bigint solicitude_id FK
        bigint actor_id FK "opcional"
        varchar estado_anterior
        varchar estado_novo
        varchar evento
        datetime data
    }
    adopcions_descarte {
        bigint id PK
        bigint adoptante_id FK
        bigint can_id FK
        datetime data
    }
    adopcions_itemchecklist {
        bigint id PK
        varchar texto
        smallint orde
        bool activo
    }
    adopcions_modelocontrato {
        bigint id PK
        int version UK
        text texto
        bool activo
        datetime data_creacion
    }
    adopcions_aceptacioncontrato {
        bigint id PK
        bigint solicitude_id FK,UK
        bigint modelo_id FK
        text texto_final "cifrado"
        varchar hash_sha256
        varchar nome
        text nif "cifrado"
        text enderezo "cifrado"
        text telefono "cifrado"
        varchar email
        datetime data
        varchar ip
    }
    contido_testemuno {
        bigint id PK
        varchar nome_persoa
        varchar nome_can
        text texto
        varchar foto
        bool publicado
        smallint orde
    }
    contido_enlace {
        bigint id PK
        varchar titulo
        varchar url
        varchar descricion
        smallint orde
    }
```

> Versión en imaxe para a memoria: [`modelo-relacional.png`](modelo-relacional.png).
> O diagrama está en [Mermaid](https://mermaid.js.org/): GitHub e moitos editores
> amósano debuxado. Tamén se pode pegar en <https://mermaid.live> para exportalo como imaxe.

## Relacións

| Relación | Tipo | Clave foránea | Ao borrar o pai |
|---|---|---|---|
| Usuario → Protectora | 1:1 (opcional) | `contas_protectora.usuario_id` (UQ) | CASCADE |
| Usuario → PerfilAdoptante | 1:1 (opcional) | `contas_perfiladoptante.usuario_id` (UQ) | CASCADE |
| Concello → Protectora | 1:N | `contas_protectora.concello_id` | PROTECT (non se pode borrar un concello en uso) |
| Concello → PerfilAdoptante | 1:N (opcional) | `contas_perfiladoptante.concello_id` | SET NULL |
| Protectora → Can | 1:N | `animais_can.protectora_id` | CASCADE |
| Can → FotoCan | 1:N | `animais_fotocan.can_id` | CASCADE |
| Usuario (adoptante) → Solicitude | 1:N | `adopcions_solicitude.adoptante_id` | CASCADE |
| Can → Solicitude | 1:N | `adopcions_solicitude.can_id` | CASCADE |
| Solicitude → HistorialSolicitude | 1:N | `adopcions_historialsolicitude.solicitude_id` | CASCADE |
| Usuario (actor) → HistorialSolicitude | 1:N (opcional) | `adopcions_historialsolicitude.actor_id` | SET NULL (o historial consérvase) |
| Usuario → Descarte | 1:N | `adopcions_descarte.adoptante_id` | CASCADE |
| Can → Descarte | 1:N | `adopcions_descarte.can_id` | CASCADE |
| Solicitude → AceptacionContrato | 1:1 (opcional) | `adopcions_aceptacioncontrato.solicitude_id` (UQ) | PROTECT (un contrato aceptado non se perde) |
| ModeloContrato → AceptacionContrato | 1:N | `adopcions_aceptacioncontrato.modelo_id` | PROTECT |

**Relación N:M:** `adopcions_solicitude` e `adopcions_descarte` resolven a relación
N:M entre persoas adoptantes e cans. A solicitude ten atributos propios (estado,
porcentaxe e datas). O descarte ten a restrición `descarte_unico (adoptante_id, can_id)`,
para que unha persoa non descarte dúas veces o mesmo can.

## Táboas sen relacións

- `adopcions_itemchecklist`: compromisos que a persoa acepta antes do contrato. Edítaos o superadmin.
- `contido_testemuno` e `contido_enlace`: contido editable da web («Finais felices» e enlaces de interese).

## Táboas propias de Django

Créanse coas mesmas migracións e non se usan directamente desde o código:

- `django_session`: datos das sesións. A cookie `sessionid` só garda a clave.
- `auth_group`, `auth_permission`, `contas_usuario_groups` e `contas_usuario_user_permissions`: permisos de Django. QueroCan non os usa, porque controla o acceso co campo `rol`.
- `django_migrations` e `django_content_type`: control interno de Django.

## Seguridade dos datos

- **Contrasinais:** `contas_usuario.password` non garda o contrasinal, senón un hash
  PBKDF2-SHA256 con sal (`pbkdf2_sha256$iteracións$sal$hash`).
- **Datos do contrato:** `texto_final`, `nif`, `enderezo` e `telefono` gárdanse cifrados
  con Fernet (AES-128 + HMAC-SHA256). Por iso son de tipo `TEXT`.
- **Integridade do contrato:** `hash_sha256` é o resumo SHA-256 do texto aceptado. Se o
  texto se modificase, o hash xa non coincidiría.
