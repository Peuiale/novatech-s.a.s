# PRISMA – Seguridad de API empresarial | NovaTech S.A.S.

**PRISMA (Protocolo de Revisión, Integración de Seguridad y Mitigación en API)** es un proyecto académico orientado al análisis, fortalecimiento y validación de la seguridad de la API empresarial de gestión de incidentes de seguridad informática de NovaTech S.A.S.

El proyecto busca identificar y corregir vulnerabilidades relacionadas con el control de acceso, la exposición de información y las configuraciones inseguras, mediante la implementación de controles de seguridad y pruebas técnicas que permitan reducir el riesgo residual de la plataforma.

---

## Objetivo general

Desarrollar un plan para minimizar el riesgo residual de la plataforma de gestión de incidentes de seguridad informática de NovaTech S.A.S. a niveles considerados aceptables, mediante el análisis, la optimización, la identificación, corrección y validación de vulnerabilidades en su API empresarial, tomando como referencia los criterios de **OWASP API Security Top 10 (2023)** y **NIST CSF 2.0**.

## Objetivos específicos

1. Identificar las vulnerabilidades y evaluar el nivel de riesgo de la API mediante pruebas controladas sobre las categorías API1, API3, API5 y API8 del OWASP API Security Top 10 (2023), documentando los hallazgos en una matriz de riesgos basada en probabilidad e impacto.

2. Aplicar medidas correctivas de seguridad, incluyendo autorización por roles, principio de menor privilegio, validación de solicitudes y configuración segura del entorno.

3. Comprobar la efectividad de las medidas implementadas mediante pruebas automatizadas, integración continua con GitHub Actions y análisis de código y dependencias con Bandit y pip-audit, comparando el riesgo inicial con el riesgo residual.

---

## Contexto del proyecto

NovaTech S.A.S. es una empresa ficticia de servicios tecnológicos que cuenta con una plataforma interna para registrar, consultar y gestionar incidentes de seguridad informática.

La API fue desarrollada utilizando Python y Django REST Framework. Permite que los empleados reporten incidentes y que el equipo de seguridad realice actividades de seguimiento, análisis y gestión según los permisos asignados.

La plataforma contempla tres roles principales:

| Rol | Permisos generales |
|---|---|
| Empleado | Registrar incidentes y consultar únicamente los propios. |
| Analista de seguridad | Consultar incidentes de la organización y gestionar su estado. |
| Administrador | Administrar y supervisar la plataforma. |

## Vulnerabilidades evaluadas

El proyecto se enfoca en cuatro categorías del OWASP API Security Top 10 (2023):

| Categoría | Vulnerabilidad | Descripción |
|---|---|---|
| API1:2023 | Broken Object Level Authorization (BOLA) | Acceso a incidentes pertenecientes a otros usuarios. |
| API3:2023 | Broken Object Property Level Authorization (BOPLA) | Exposición o modificación de propiedades sensibles de los objetos. |
| API5:2023 | Broken Function Level Authorization (BFLA) | Ejecución de operaciones sin los permisos correspondientes al rol. |
| API8:2023 | Security Misconfiguration | Configuraciones inseguras y exposición de información sensible del entorno. |

## Controles de seguridad implementados

Se han realizado modificaciones directamente sobre el código fuente de la API para fortalecer sus mecanismos de autorización y configuración.

### 1. API1 – Broken Object Level Authorization (BOLA)

- Modificación del método `get_queryset()` en `incidents/views.py`.
- Implementación de filtrado de incidentes según el usuario autenticado.
- Restricción para que los empleados consulten únicamente los incidentes que han reportado.
- Conservación de los permisos de consulta necesarios para analistas y administradores.

### 2. API3 – Broken Object Property Level Authorization (BOPLA)

- Modificación de `incidents/serializers.py`.
- Incorporación de `IncidentReadSerializer`.
- Control de los campos expuestos durante las operaciones de lectura.
- Exclusión del campo `internal_notes` para evitar la exposición de observaciones internas.

### 3. API5 – Broken Function Level Authorization (BFLA)

- Implementación en `incidents/permissions.py` del permiso `IsAnalystOrAdminForUpdate`, que limita las actualizaciones de incidentes a `ANALYST` y `ADMIN`.
- Incorporación de `IsAdminRole` para restringir la gestión de usuarios al rol `ADMIN`.
- Creación de `/api/usuarios/` para listar, crear, consultar y modificar usuarios. Las contraseñas se validan y almacenan con hash; los privilegios de Django no se exponen.

### Protección del inicio de sesión

- El endpoint `POST /api/token/` permite cinco intentos fallidos por minuto y por IP; el siguiente responde `429 Too Many Requests` con la cabecera `Retry-After`.
- Un inicio de sesión exitoso reinicia el contador de intentos fallidos de esa IP.
- La colección de Postman incluye un script pre-solicitud que obtiene el JWT usando las variables de entorno `username` y `password`.

### 4. API8 – Security Misconfiguration

- Modificación de `config/settings.py`.
- Configuración del parámetro `DEBUG` mediante variables de entorno.
- Eliminación del valor predeterminado de `SECRET_KEY` definido directamente en el código.
- Configuración de la clave secreta mediante variables de entorno.
- Actualización de `.env.example` para proporcionar una referencia de configuración sin exponer credenciales reales.

## Tecnologías y herramientas

| Tecnología | Uso |
|---|---|
| Python | Lenguaje de programación de la API. |
| Django REST Framework | Framework para el desarrollo de la API REST. |
| Docker | Preparación y ejecución del entorno de laboratorio. |
| Git y GitHub | Control de versiones y gestión del código fuente. |
| Postman | Pruebas de solicitudes HTTP y validación de controles de acceso. |
| GitHub Actions | Integración continua y automatización de pruebas. |
| Bandit | Análisis estático de seguridad del código Python. |
| pip-audit | Identificación de vulnerabilidades conocidas en dependencias. |

## Validación y pruebas de seguridad

Las modificaciones se comprueban en un entorno local de laboratorio mediante solicitudes HTTP realizadas con Postman y cuentas de prueba con diferentes roles.

El proceso de validación contempla:

- Comparación del comportamiento de la API antes y después de las correcciones.
- Verificación de restricciones de acceso a incidentes.
- Comprobación de los campos expuestos por los serializadores.
- Validación de permisos para operaciones de actualización.
- Revisión de la configuración y protección de secretos.
- Ejecución de pruebas automatizadas y análisis de seguridad.

La automatización con GitHub Actions y los análisis con Bandit y pip-audit forman parte del proceso de validación previsto para el proyecto.

## Actividades pendientes y mejoras

Como parte del fortalecimiento de la API se contemplan las siguientes actividades:

- Revisar los permisos correspondientes a otros perfiles, como el gerente.
- Completar la automatización de pruebas mediante GitHub Actions.
- Ejecutar y documentar los análisis de seguridad con Bandit y pip-audit.
- Comparar los resultados de riesgo inicial y residual.

Las rutas de autenticación y usuarios, los roles permitidos y las respuestas `429` se documentan en [docs/api.md](./docs/api.md).

Para probar la API, importa la colección `postman/collections/Novatech/Operacion Escudo.postman_collection.json` y el entorno `postman/environments/Operacion Escudo.postman_environment.json` en Postman. Configura `username` y `password` con una cuenta de laboratorio; la colección obtiene el JWT antes de cada solicitud. Las llamadas a `/api/usuarios/` requieren una cuenta `ADMIN`.

## Instalación y configuración

Para trabajar con el proyecto se requiere:

- Python.
- Docker y Docker Compose.
- Git.
- Postman (para las pruebas de la API).

### Configuración del entorno

1. Clonar el repositorio:

   ```bash
   git clone URL_DEL_REPOSITORIO
   ```

2. Ingresar al directorio del proyecto:

   ```bash
   cd NOMBRE_DEL_REPOSITORIO
   ```

3. Crear el archivo `.env` tomando como referencia `.env.example`.

4. Configurar las variables de entorno necesarias, incluyendo `SECRET_KEY` y `DEBUG`.

5. Iniciar el entorno de laboratorio utilizando la configuración Docker del proyecto.

**Importante:** No se deben subir al repositorio archivos `.env` reales, tokens, contraseñas ni claves secretas.

## Marco de referencia

El desarrollo de PRISMA toma como referencia:

- **OWASP API Security Top 10 (2023):** identificación y mitigación de vulnerabilidades en API.
- **NIST Cybersecurity Framework (CSF) 2.0:** gestión y tratamiento de riesgos de ciberseguridad.
- **NIST SP 800-218 (SSDF):** prácticas de desarrollo seguro de software.

## Consideraciones de seguridad

Todas las pruebas de seguridad se realizan exclusivamente en un entorno de laboratorio autorizado, utilizando cuentas y datos ficticios.

El proyecto tiene fines académicos y de investigación. No se deben ejecutar pruebas sobre sistemas de terceros ni sobre plataformas en producción sin la autorización correspondiente.

---

## Participantes

**Desarrolladores e investigadores:**

- **Daniela López Payares** – Proyecto PRISMA.
- **Kevin López Forero** – Proyecto PRISMA.

**Asesora académica:**

- Nayibe Stella Holguín González.

**Institución:** Corporación Universitaria Minuto de Dios – UNIMINUTO.

**Programa:** Especialización en Ciberseguridad.

**Sede:** Soacha, Colombia.

**Año:** 2026.

---

*PRISMA – Fortaleciendo la seguridad, reduciendo vulnerabilidades y minimizando el riesgo residual de las API empresariales.*