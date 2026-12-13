<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README_EN.md) · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · [🇨🇳 简体中文](README_ZH_CN.md) · 🇪🇸 **Español** · [🇹🇷 Türkçe](README_TR.md)

<a id="automated-deployment-of-3x-ui--xray-core-on-your-own-vps"></a>
<a id="despliegue-automático-de-3x-ui--xray-core-en-tu-propio-vps"></a>

<img src="docs-site/assets/readme/architecture-en.png" width="900" alt="Instalación automática de 3x-ui y Xray en tu VPS con nginx">

<h1 align="center">3X-UI AUTO NGINX</h1>

<a id="instalación-automática-de-3x-ui-y-xray-en-tu-vps-con-nginx"></a>

<h2>Instalación automática de 3x-ui y Xray-core en tu VPS</h2>

<p>VLESS REALITY · XHTTP · Hysteria2 · Nginx</p>

[![Instalar](https://img.shields.io/badge/Instalar-F57833?style=for-the-badge)](#installation)
[![Actualizar](https://img.shields.io/badge/Actualizar-356FA8?style=for-the-badge)](#installation-vs-update)
[![Documentación](https://img.shields.io/badge/Documentaci%C3%B3n-7046A8?style=for-the-badge)](https://xpromsx.github.io/3x-ui-auto-nginx/en/)
[![Apoyar el proyecto](https://img.shields.io/badge/Apoyar%20el%20proyecto-EA4AAA?style=for-the-badge)](#support-development)

[![Releases](https://img.shields.io/github/v/release/xPROMSx/3x-ui-auto-nginx)](https://github.com/xPROMSx/3x-ui-auto-nginx/releases)
[![Downloads](https://img.shields.io/github/downloads/xPROMSx/3x-ui-auto-nginx/total?label=Downloads)](https://github.com/xPROMSx/3x-ui-auto-nginx/releases)
[![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)](#technical-details)
[![Debian](https://img.shields.io/badge/Debian-13-A81D33?logo=debian&logoColor=white)](#technical-details)

[📣 Canal de Telegram](https://t.me/promsdev) · [📚 Todas las guías del proyecto y de 3x-ui](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/)

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/">
  <picture>
    <source media="(max-width: 680px)" srcset="docs-site/assets/readme/premium-en-mobile.svg">
    <img src="docs-site/assets/readme/premium-en.svg" width="900" alt="Descubre VPS PREMIUM MANAGER">
  </picture>
</a>

</div>

**3X-UI AUTO NGINX** es un instalador gratuito de [3x-ui](https://github.com/MHSanaei/3x-ui) y Xray para tu VPS. Solo necesitas indicar dos dominios y ejecutar un comando. El script configura Nginx, los certificados HTTPS, las conexiones REALITY, XHTTP y Hysteria2, un enlace de suscripción y un sitio de camuflaje. El menú permite cambiar dominios, administrar copias, conectar dos servidores en cascada y configurar un DNS privado. Las instalaciones compatibles ya pueden actualizarse sin reinstalar el servidor.

> [!IMPORTANT]
> **Descarga siempre el [gestor estable actual](#download-manager) antes de realizar tareas de mantenimiento.** Ejecutar solo `bash x-ui-latest.sh` abre el script guardado; no descarga una nueva versión.
>
> - Para actualizar un servidor en funcionamiento, elige **7 — Update**, no Installation. La instalación sustituye los datos administrados tras confirmarla.
> - Actualiza 3x-ui a través del gestor del proyecto. Desactiva las entradas preconfiguradas que no uses en vez de eliminarlas o recrearlas, y conserva sus registros Host administrados.
>
> [Qué puedes cambiar manualmente](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes) · [Guía de actualización](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/)

<a id="-why-this-project"></a>
<a id="why-this-project"></a>

## ✨ ¿Por qué elegir este proyecto?

<div align="center">

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/start/"><img src="docs-site/assets/readme/install-en.png" alt="Instalar el proyecto por primera vez" width="400"></a>
<a href="#cover-sites"><img src="docs-site/assets/readme/web-en.png" alt="🌐 Sitios de camuflaje y HTTP/3" width="400"></a>

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/"><img src="docs-site/assets/readme/cascade-en.png" alt="Cascada" width="400"></a>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/"><img src="docs-site/assets/readme/security-en.png" alt="Guía de seguridad del VPS" width="400"></a>

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/"><img src="docs-site/assets/readme/backup-en.png" alt="Copias, restauración y clientes" width="400"></a>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/"><img src="docs-site/assets/readme/dns-en.png" alt="AdGuard Home y DNS personal" width="400"></a>

</div>

### Qué obtienes

- **Un servidor listo sin configuración manual.** REALITY, XHTTP y Hysteria2 quedan configurados; recibes la dirección del panel y, si creas el primer cliente, un enlace de suscripción. No necesitas Docker ni otro servidor web.
- **[Actualizaciones sin reinstalar](#installation-vs-update).** Para instalaciones compatibles desde v3.0.0, con copia previa y conservación de clientes, suscripciones, claves y ajustes.
- **Sitios de camuflaje completos.** Sitios multipágina con navegación e ilustraciones, al menos 2592 combinaciones y camuflaje HTTP/3 de Hysteria2.
- **Un menú para administrar el servidor.** Cambia dominios, gestiona copias, configura la cascada y consulta direcciones. Los certificados de Let's Encrypt se renuevan sin detener nginx.
- **Cascada, rutas flexibles y salida de reserva.** Conecta VPS, elige rutas para sitios y clientes y añade un balanceador.
- **Copias y transferencia de clientes.** Backup v3 recupera todo el entorno o transfiere clientes y rutas de suscripción a una instalación nueva. Conserva el dominio del panel y los tipos de suscripción necesarios para mantener las URL.
- **Seguridad del VPS.** HTTPS, UFW con acceso SSH protegido, límites de solicitudes públicas y, opcionalmente, Fail2ban, DNS cifrado y actualizaciones de seguridad.
- **DNS personal y proxy Telegram WEB.** AdGuard Home con DoH y DoT opcional; el gestor independiente de Telegram está disponible desde el menú.

**El proyecto es completamente gratuito.** Todas las funciones están disponibles sin suscripciones obligatorias ni restricciones de pago.

<p align="center">
<a href="docs/SUPPORT_ES.md"><img src="docs-site/assets/readme/support-en.png" alt="Apoyar el proyecto" width="586"></a>
</p>

## 📚 Por dónde empezar

| Tu objetivo | Guía |
| --- | --- |
| Instalar el proyecto por primera vez | [Primeros pasos](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/) |
| Actualizar o migrar a una versión nueva | [Guía de actualización](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/) |
| Hacer copias o transferir datos | [Copias, restauración y clientes](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/) |
| Configurar DNS personal y DoH en Happ | [AdGuard Home y DNS personal](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh) |
| Conectar dos VPS en cadena | [Cascada](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) |
| Montar tu propio proxy de Telegram | [Proxy Telegram WEB](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/) |

[Todas las guías en inglés](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/) · [Última versión](https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest)

<a id="installation"></a>
<a id="-quick-start"></a>
<a id="quick-start"></a>

## 🚀 Inicio rápido

**Necesitarás:**
- Un VPS limpio con Ubuntu 24.04, 26.04 o Debian 13.
- Dos dominios distintos con DNS apuntando a la IP del VPS, para el panel y REALITY.
- Acceso entrante a TCP/80, TCP/443 y UDP/443; TCP/853 solo para DoT.
- Acceso SSH con permisos root. Si accedes con un usuario con sudo, ejecuta `sudo -i` en el VPS.

Si es tu primer servidor, sigue la guía de instalación paso a paso, incluida la preparación de dominios y la primera conexión. [Primeros pasos](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/).

> [!CAUTION]
> En un VPS en funcionamiento, elige **1 - Installation** solo para una reinstalación deliberada: tras confirmar, se eliminan los datos administrados anteriores. Usa Update en instalaciones compatibles desde v3.0.0; en caso contrario, guarda un Backup fuera del VPS y sigue la guía de instalación nueva y transferencia de clientes. [Instalación nueva y recuperación de clientes](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall).
>
> Si detecta una instalación existente, el script advierte de que eliminará los datos gestionados y solicita escribir **YES** exactamente. La reinstalación sustituye la base de datos de 3X-UI y la configuración de nginx. Además:
> - si antes tenías XTLS Vision y ahora no lo seleccionas (o eliges otro dominio), elimina el certificado del antiguo dominio Vision creado por el instalador. Avisará de ello antes de pedir YES;
> - si antes tenías AmneziaWG y ahora no lo seleccionas, se cierra el puerto 8443/udp (sin aviso independiente).
>
> **Guarda antes una copia de Backup fuera del VPS.**

En el VPS, como root (si accediste con un usuario con permisos sudo, ejecuta primero `sudo -i`):

<a id="download-manager"></a>

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

Elige **1 — English**. Se abrirá el menú principal. En un VPS limpio, selecciona **1 — Installation**. Al terminar, guarda en privado las credenciales del panel y la URL de suscripción, añade la suscripción a tu aplicación cliente y prueba una conexión.

### Un gestor para administrar el servidor

<p align="center">
  <img src="docs-site/assets/readme/menu-en.png" alt="Menú principal de 3X-UI AUTO NGINX en inglés" width="512">
</p>

El menú permite instalar y actualizar el proyecto, cambiar dominios, crear y restaurar copias, configurar la cascada y el proxy de Telegram. **6 - My server details** muestra las direcciones de los servicios y los usuarios, no las contraseñas. **7 - Update** sirve para instalaciones compatibles desde v3.0.0. Ejecutar sin parámetros abre el gestor y requiere una terminal SSH interactiva.

<details>
<summary><strong>Descarga alternativa — si GitHub Releases no está disponible</strong></summary>

**La rama `main` contiene una versión alfa del proyecto.** No se recomienda instalarla. Utiliza la versión estable con el comando principal de arriba.

```bash
curl -fSL https://raw.githubusercontent.com/xPROMSx/3x-ui-auto-nginx/main/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

</details>

<a id="installation-options"></a>

### Opciones de instalación

Hay siete preguntas principales de instalación, algunas con opciones adicionales. Los valores predeterminados sirven para la mayoría de los usuarios.

| Nº | Pregunta | Recomendación |
| --- | --- | --- |
| 1 | Dominio del panel | Tu primer dominio |
| 2 | Dominio REALITY | Tu segundo dominio |
| 3 | Seguridad avanzada del VPS | `Y` |
| 4 | Conexiones adicionales (se eligen por separado) | `N` si no las necesitas |
| 5 | Sitios rusos mediante WARP | `N` para una instalación internacional típica y para el VPS de entrada |
| 6 | AdGuard Home | `N` si no necesitas DNS personal |
| 7 | Cliente y suscripción | `Y` en la primera instalación, `N` al transferir clientes |

[Primeros pasos](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/)

<details>
<summary><strong>Dominios, parámetros de inicio y opciones adicionales</strong></summary>

<a id="1--3x-ui-panel-domain"></a>

### 1. 🌐 Dominio del panel 3X-UI

Indica el dominio de acceso al panel de administración, las suscripciones y los servicios web adicionales.

<a id="2--vless-reality-domain"></a>
<a id="2-️-vless-reality-domain"></a>

### 2. 🛰️ Dominio de VLESS REALITY

Indica un segundo dominio para REALITY. Los registros DNS de ambos dominios deben apuntar a la IP de tu VPS.

**Advertencia:** ejecutar el script con parámetros de instalación inicia Installation directamente, sin pasar por la selección de idioma ni el menú principal. Úsalo solo en un VPS limpio o para una reinstalación deliberada tras guardar un Backup fuera del VPS. Puedes indicar ambos dominios en la línea de comandos:

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh -subdomain panel.example.com -reality_domain reality.example.com
```

Sustituye `panel.example.com` y `reality.example.com` por tus propios dominios. Las funciones opcionales se seguirán eligiendo de forma interactiva.

<a id="3--enhanced-vps-security"></a>

### 3. 🔐 Seguridad avanzada del VPS

El instalador configura Fail2ban para proteger SSH, DNS cifrado del sistema (DoT) y actualizaciones de seguridad automáticas. Si se cumplen las condiciones, también crea un archivo swap de 1 GiB, independientemente de la opción de seguridad avanzada.

- **Actualizaciones de seguridad automáticas.** Las listas de paquetes se actualizan a las 02:30 y las actualizaciones se instalan a las 02:50.
- **Reinicio automático — 04:38.** Si una actualización requiere reiniciar, el servidor lo hará a esa hora, **incluso con sesiones de usuario activas**, lo que puede interrumpir las conexiones.

Los horarios corresponden a la zona horaria local del VPS.

**Importante:** esta opción no desactiva el acceso SSH mediante contraseña ni sustituye la administración del servidor. Configura primero el acceso con claves SSH y después desactiva manualmente la autenticación por contraseña.

[Ajustes de seguridad del VPS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

### 4. 🧩 Conexiones adicionales

REALITY, XHTTP y Hysteria2 se configuran automáticamente. Puedes añadir WebSocket, Trojan gRPC, XTLS Vision, AmneziaWG y XHTTP para CDN por separado.

Si respondes `N`, no se crea ninguna conexión adicional y se omiten las preguntas 4.1 a 4.4. Si respondes `y`, podrás elegir cada tipo por separado.

#### 4.1. WebSocket y Trojan gRPC

Con `y` se crean las dos conexiones activadas. Con `N` no se crea ninguna.

<a id="4--vless-xtls-vision"></a>

#### 4.2. 🔗 VLESS XTLS Vision

**XTLS Vision necesita un tercer dominio**, distinto de los usados para el panel y REALITY. Su registro DNS debe apuntar a la IP del VPS. El certificado HTTPS y el enrutamiento nginx se configuran automáticamente.

<a id="5--amnezia-wg"></a>

#### 4.3. 🔑 Amnezia WG

El instalador configura AmneziaWG 3.1 en **UDP/8443** y añade automáticamente la regla necesaria de UFW.

Después, crea un cliente en el panel 3X-UI para obtener una configuración o un enlace `vpn://` para una aplicación Amnezia compatible.

El instalador crea la conexión del servidor, pero no genera clientes AmneziaWG automáticamente.

<a id="xhttp-cdn"></a>

#### 4.4. 🌐 VLESS + XHTTP para CDN

> `Add an additional CDN-compatible XHTTP connection? [y/N]:`

Por defecto se activa el cifrado adicional VLESS ML-KEM-768 native entre el cliente y Xray, compatible con Vision. El núcleo del cliente debe admitir VLESS Encryption; se puede desactivar en el panel.

*Conexión adicional · No se instala por defecto (`N`)*

Se crea una conexión VLESS independiente con transporte XHTTP en modo packet-up, preparada para usarla a través de una CDN. La conexión se crea desactivada en 3X-UI.

Se utiliza el dominio HTTPS existente del panel, sin necesidad de otro dominio ni certificado. Una vez activada, la conexión también se puede usar directamente, sin CDN.

Para utilizar una CDN, debes configurar tu proveedor y ajustar los parámetros de Host en 3X-UI. El instalador no configura servicios CDN; proporciona un perfil de servidor listo para adaptarlo a tus necesidades.

<a id="warp-ru"></a>

### 5. 🌐 Sitios rusos a través de Cloudflare WARP

*Enrutamiento opcional · Activado por defecto en el menú ruso (`Y`) y desactivado en el inglés (`N`)*

Si vas a usar este VPS como servidor de entrada de una cascada, elige `N`. WARP no es compatible con el servidor de entrada, pero sí puede usarse en el de salida.

Al activar la función, el instalador registra un dispositivo en Cloudflare y acepta sus condiciones de servicio.

El instalador añade una salida llamada `warp-masque` y tres reglas de enrutamiento a la configuración de Xray:

- **WARP - RU:** dominios rusos de `geosite:category-ru`.
- **WARP - RU2:** direcciones IP de `geoip:ru`.
- **WARP - RU3:** `ipify.org`, `ifconfig.me`, `checkip.amazonaws.com`, `ipapi.is`, `iplocate.io`, `ip.sb` y `2gis.com`.

Las reglas se añaden al final de la lista. Las reglas anteriores conservan su prioridad. No es un perfil de conexión independiente para el cliente ni una VPN de todo el sistema: el enrutamiento se realiza dentro de Xray.

[Conexiones, nginx y WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<a id="7--adguard-home--dns-over-https"></a>
<a id="6--adguard-home--dns-over-https"></a>

### 6. 🛡️ AdGuard Home + DNS-over-HTTPS y DNS-over-TLS

Tu propio DNS para bloquear anuncios y rastreadores, administrar clientes y cifrar consultas. Los dispositivos pueden utilizar DoH o DoT opcional (por ejemplo, «DNS privado» de Android).

No hace falta un dominio adicional.

Estas direcciones aparecen al terminar la instalación y después en **6 - My server details**. No podrás recuperar ahí la contraseña de AdGuard Home: guárdala al instalar.

AdGuard Home es independiente del DNS del sistema del VPS. Instalarlo no hace que el VPS, Xray o las aplicaciones cliente lo utilicen automáticamente. Configura el DNS en el dispositivo o aplicación que quieras utilizar y comprueba el registro de consultas de AdGuard Home.

La ruta DoH aleatoria basta para uso personal si no hay una lista de clientes permitidos configurada. Mantén la URL en privado: una ruta aleatoria es más difícil de adivinar, pero no es autenticación.

El [ClientID](https://adguard-dns.io/kb/adguard-home/clients/#clientid) es opcional. Ayuda a identificar dispositivos, asignar reglas individuales y restringir el acceso, especialmente en instalaciones antiguas con la ruta predecible `/dns-query`. Crea clientes persistentes con identificadores aleatorios largos y añádelos en **Settings → DNS settings → Access settings → Allowed clients** si quieres restringir el acceso. Conserva las demás entradas necesarias.

[AdGuard Home y DNS personal](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/)

#### 6.1. DNS-over-TLS (DoT)

DoT se utiliza sobre todo con «DNS privado» de Android, que solo admite un nombre de host. Si no lo necesitas, deja `N`.

- DoT recibe consultas en `panel.example.com`, puerto **853**. Se añade automáticamente la regla UFW y se utiliza el certificado del dominio del panel.
- **El puerto 853 está abierto a todo internet.** DoT no transmite ClientID; cualquiera que conozca la dirección puede conectarse. Las conexiones simultáneas se limitan a unas 50 por IP de origen.
- En los registros de AdGuard Home, las consultas DoT aparecen como `127.0.0.1`, porque Nginx las reenvía localmente. No se pueden distinguir los dispositivos DoT.
- Si hay una lista de clientes permitidos, añade `127.0.0.1` para que DoT siga funcionando; consulta la explicación de ClientID anterior.

[Configurar o desactivar DoT](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#device-dot)

<a id="7--creación-automática-del-cliente-y-la-suscripción"></a>

<a id="8--creación-automática-del-cliente-y-la-suscripción"></a>

<a id="7--automatic-client-and-subscription"></a>
<a id="8--automatic-client-and-subscription"></a>

### 7. 👤 Creación automática del cliente y la suscripción

Elige Y para crear el primer cliente o N si vas a restaurarlos desde un Backup. Añade el enlace de suscripción a una aplicación compatible.

</details>

Al terminar se mostrarán **la URL del panel, el usuario y la contraseña, la URL de diagnóstico y el enlace de suscripción** (si elegiste crear un cliente). Si instalaste AdGuard Home, también verás la dirección de administración, la contraseña y el endpoint DoH. También se muestra el resultado de la configuración de WARP.

> [!IMPORTANT]
> Si Installation muestra `PARTIAL` o una advertencia, comprueba **Core stack** (servicios principales) y **Project Update** (disponibilidad de Update) en el informe final. Una reversión segura de una función opcional, por ejemplo DoT del sistema, puede mantener los servicios operativos y Update disponible. No reinstales sin diagnosticar; investiga el error si no se ha confirmado el funcionamiento de los servicios principales o la reversión.

Si una actualización del sistema operativo requiere reiniciar, el instalador lo indicará. **El primer reinicio es manual**: ejecuta `sudo reboot`.

<a id="installation-vs-update"></a>

## 🔄 Actualizar o migrar a una versión nueva

<a id="actualizar-el-proyecto"></a>
<a id="update-in-place"></a>
<a id="updating-the-project"></a>

### Actualizar sin reinstalar

**Instalaciones compatibles desde v3.0.0:** descarga el gestor estable actual aunque ya tengas una copia en el VPS. Comprueba la compatibilidad, crea y verifica un Backup v3 antes de realizar cambios y actualiza la configuración administrada y los componentes antiguos cuando sea necesario. Se conservan clientes, suscripciones, claves, ajustes del panel, cascada y reglas de enrutamiento.

> [!CAUTION]
> **Mantén la compatibilidad con Update.** Desactiva las conexiones de entrada preconfiguradas que no uses en vez de eliminarlas o crearlas de nuevo; no elimines sus registros Host administrados. Puedes añadir tus propias entradas. Actualiza 3x-ui a través del proyecto: Update rechaza un panel más reciente que la versión verificada del gestor descargado. Si el gestor estable actual ya admite la versión instalada, la conserva; no hace falta volver a una versión anterior. Se admite actualizar Xray manualmente: Update conserva un núcleo de versión igual o posterior y actualiza uno anterior. Es preferible usar el núcleo incluido con el panel verificado; otra versión puede afectar al funcionamiento del panel o de las conexiones. Crea una copia antes de hacer cambios manuales. [Detalles](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes).

**[Guía paso a paso de Update](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#why-no-update)**

En el VPS en funcionamiento, como root (usa `sudo -i` si es necesario), ejecuta:

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

Elige **1 — English → 7 — Update**, lee la advertencia y confirma con `y`.

`SUCCESS` indica que la actualización ha terminado; `UP TO DATE` indica que no hacía falta actualizar. Comprueba el panel y la conexión de un cliente, y guarda la nueva copia fuera del VPS si se creó. Las conexiones pueden interrumpirse brevemente, los sitios de camuflaje administrados pueden regenerarse y las modificaciones manuales de Nginx o del transporte administrados pueden sustituirse. Actualiza los perfiles de cliente si es necesario.

Update requiere una instalación compatible (`update_contract=1`) y no añade opciones de instalación que no seleccionaste. Si falla, revisa el error y el resultado de la reversión. Si aparece `ROLLBACK UNVERIFIED`, detente y conserva la copia y los archivos de recuperación; no reinstales.

[Guía de recuperación ante errores](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#update-error)

<a id="update-from-2x"></a>

### Migrar desde 2.x

**Migración desde 2.x, desde una instalación sin compatibilidad confirmada con Update o reinstalación deliberada con una configuración limpia:**

1. Crea un Backup v3 y descárgalo fuera del VPS. Guarda por separado las conexiones de salida personalizadas, reglas de enrutamiento y otros ajustes.
2. Instala la nueva versión en el VPS actual o en uno nuevo. Usa el dominio anterior del panel para conservar las URL de suscripción y omite la creación automática del cliente.
3. Selecciona **3 — Backups → 4 — Restore clients and subscriptions** y elige el archivo.
4. Vuelve a aplicar tus ajustes personalizados, actualiza las suscripciones y prueba las conexiones.

Restore completo recupera la configuración archivada; no actualiza el proyecto.

**[Instalación nueva y recuperación de clientes](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall)**

[Restauración completa](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore)

Usa Update para obtener las versiones de componentes verificadas por el proyecto. Un panel más reciente puede bloquear Update, pero se conserva un núcleo Xray de versión igual o posterior. Actualiza nginx, el núcleo de Linux y los demás paquetes por separado con las herramientas del sistema operativo.

<a id="cover-sites"></a>

## 🌐 Sitios de camuflaje y HTTP/3

**Sitios web completos en lugar de páginas de relleno.** Cada instalación nueva crea automáticamente sitios multipágina distintos para el panel y REALITY. Hay al menos 2592 combinaciones preparadas de diseño y textos, con navegación funcional, ilustraciones y diseño adaptable a móviles. XTLS Vision, si se activa, recibe su propio sitio.

**Cada instalación tiene su propia apariencia.** Los nombres, colores, imágenes, iconos y textos se personalizan automáticamente. Las páginas adicionales contienen distintos artículos y fechas de publicación. El diseño elegido se conserva al realizar Backup/Restore y al cambiar dominios. Durante Update, los sitios de camuflaje administrados pueden regenerarse.

**Hysteria2 con camuflaje HTTP/3.** Las solicitudes HTTPS normales por TCP y las solicitudes HTTP/3 no autenticadas por UDP en el dominio de REALITY muestran el mismo sitio completo. El panel y las suscripciones permanecen aislados del camuflaje HTTP/3 público.

**Protección contra el exceso de solicitudes HTTP.** Desde v2.9.0, en las instalaciones nuevas Nginx limita los sitios de camuflaje públicos a 20 solicitudes por segundo por IP y sitio, y 200 por segundo en total por sitio, con ráfagas permitidas. Las solicitudes excedentes reciben HTTP 429 con una página de error acorde al sitio. Estos límites no afectan a las conexiones proxy, el panel, las suscripciones, AdGuard Home ni Telegram WEB Proxy. No sustituyen la protección contra DDoS.

<a id="-connection-profiles"></a>

<a id="connection-profiles"></a>

## 🚀 Perfiles de conexión

| Conexión | Cuándo se crea |
| --- | :---: |
| VLESS + REALITY | ✅ Siempre, activada |
| VLESS + XHTTP | ✅ Siempre, activada |
| Hysteria2 | ✅ Siempre, activada |
| VLESS + WebSocket (TLS) | 🔧 Opcional, activada si se elige |
| Trojan + gRPC | 🔧 Opcional, activada si se elige |
| VLESS + XTLS Vision | 🔧 Opcional, necesita tercer dominio |
| Amnezia WG | 🔧 Opcional |
| VLESS + XHTTP para CDN | 🔧 Opcional, creada desactivada |

REALITY, XHTTP y Hysteria2 funcionan inmediatamente después de instalar. Las demás conexiones solo se crean si respondes `y` a la pregunta sobre conexiones adicionales (paso 4). Las que no elijas no se crean.

XHTTP para CDN se crea desactivada y no aparece en las suscripciones hasta que la actives y asocies un cliente. En los servidores instalados antes de 2.7.0, WebSocket y Trojan gRPC siguen existiendo, desactivados como antes.

Puedes crear clientes durante la instalación o después desde el panel. AmneziaWG necesita un cliente aparte. La compatibilidad depende de la aplicación cliente y su versión; XHTTP para CDN también depende del proveedor.

[Conexiones, nginx y WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<a id="subscriptions"></a>

### Suscripciones

Las suscripciones estándar, JSON y **Mihomo / Clash** se sirven mediante nginx y HTTPS. `provider=1` devuelve la suscripción original para los proveedores de proxy en lugar de una configuración completa de Clash.

<a id="nodes"></a>

## 🌐 Gestionar varios VPS mediante nodos de 3x-ui

Un nodo es otro panel 3x-ui administrado desde el panel principal. Puedes gestionar clientes y entradas de varios servidores y combinar sus perfiles de conexión en una misma suscripción. Por ejemplo, añade un servidor de entrada de la cascada al panel de salida existente y ofrece a determinados clientes solo las conexiones de entrada o XHTTP en ambos VPS, sin cambiar sus URL de suscripción.

**Antes de retirar las conexiones antiguas:** comprueba el intervalo de actualización de suscripciones del panel principal y si la actualización automática está activa en la aplicación. Añade primero las conexiones nuevas, confirma que se han descargado y funcionan y, después, desvincula las antiguas. Los nodos y el enrutamiento en cascada son funciones distintas. Actualiza cada panel mediante el gestor del proyecto, no desde Nodes.

[Guía paso a paso](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/nodes/) · [Documentación de nodos de 3x-ui (en inglés)](https://github.com/MHSanaei/3x-ui/blob/v3.12.0/docs/content/docs/en/operations/multi-node.mdx).

<a id="change-domains"></a>

## 🌐 Cambiar dominios

En el menú principal, selecciona **2 — Change Domains**. Puedes cambiar el dominio del panel, el de REALITY o ambos sin reinstalar. Los nuevos registros DNS deben apuntar al VPS; el puerto TCP/80 debe estar accesible para emitir los certificados. Los dominios deben ser diferentes entre sí y del dominio de Vision.

Antes de los cambios se crea automáticamente un Backup v3 completo. Se conservan clientes, claves, ajustes y estadísticas de tráfico. El dominio de Vision no cambia. Después, puede que tengas que actualizar las URL de suscripción y la configuración de los clientes.

Solo se admiten instalaciones del proyecto que puedan reconocerse, incluidas las instalaciones v2.1.7 compatibles. Si ocurre un error, **no elimines las copias ni los datos de recuperación**. Si aparece `ROLLBACK_UNVERIFIED`, detente y conserva los datos de diagnóstico. [Detalles, limitaciones y recuperación](docs/MANAGER.md#change-domains).

[Cambiar dominios paso a paso](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/)

<a id="backup--restore"></a>

<a id="backup-restore"></a>

## 💾 Copias de seguridad y restauración

En el menú principal, abre **3 — Backups** para crear copias, consultar los archivos disponibles o restaurarlos. Puedes utilizar una copia después de reinstalar el sistema operativo o al cambiar de VPS. Para restaurarla, deben coincidir el sistema operativo, su versión y la arquitectura del procesador.

Backup v3 completo recupera el entorno administrado archivado, mientras que **Restore clients and subscriptions** transfiere únicamente los datos de usuarios a una instalación nueva. Utiliza [Update](#installation-vs-update) para las instalaciones compatibles. El gestor actual admite Backup v3 (creado desde la versión v2.4.0 del proyecto); no admite formatos de archivo anteriores. La versión del formato de copia es distinta de la versión del proyecto. Los datos de TWPM se administran por separado y Restore completo se bloquea si TWPM está instalado en el VPS de destino.

En un VPS nuevo, Restore desde el menú espera a que termine la actualización automática del sistema (hasta 60 minutos). No reinicies el servidor durante ese tiempo.

Los archivos Backup v3 se guardan en `/var/backups/x-ui/`. Guarda una copia fuera del VPS: contienen contraseñas, claves privadas y datos de clientes.

| Tu objetivo | Guía |
| --- | --- |
| Crear y descargar una copia | [Crear una copia](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#create-backup) |
| Volver al estado anterior o trasladar todo el entorno | [Restauración completa](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore) |
| Conservar clientes y rutas de suscripción en una instalación nueva | [Transferir clientes](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients) |

<a id="recovery-on-a-new-vps"></a>

<a id="restore-on-new-vps"></a>

### Restauración en un VPS nuevo

Utiliza un VPS limpio con la misma familia y versión del sistema operativo y arquitectura que la copia. Copia el archivo Backup v3 a un directorio privado del VPS, por ejemplo `/var/backups/x-ui/`. Si cambia la IP, apunta los dominios a la nueva.

1. Conéctate por SSH como root y descarga y ejecuta el gestor estable con el comando de [Inicio rápido](#installation).
2. Selecciona **3 — Backups → 3 — Restore backup**, no Installation. Elige el archivo y confirma.
3. Sigue las preguntas de Security y UFW. Comprueba el panel, las suscripciones, las conexiones proxy y los servicios adicionales.

No instales previamente el proyecto. Restore completo recupera la configuración archivada. El acceso SSH, el sistema operativo y otros servicios siguen siendo responsabilidad del administrador. Restore completo se bloquea si TWPM está instalado en el VPS de destino; guarda y administra sus datos por separado.

<details>
<summary><strong>Comandos avanzados y extracción de emergencia</strong></summary>

También puedes utilizar estos comandos como root:

```bash
x-ui-backup backup
x-ui-backup list
```

**Antes de restaurar:** el comando de restauración sustituye los datos administrados. A diferencia del menú, no activa UFW ni configura los ajustes adicionales de Security. Sustituye `ARCHIVE.tar.gz` por el nombre de tu copia de confianza.

```bash
x-ui-backup restore /var/backups/x-ui/ARCHIVE_NAME.tar.gz
```

Si Restore no está disponible, extrae los archivos para una recuperación manual sin instalar paquetes ni iniciar servicios. Necesitas Bash, Python 3 y acceso al archivo y al destino; no hace falta root:

```bash
x-ui-backup extract /path/to/archive.tar.gz ./recovered-backup
```

El directorio de destino debe ser nuevo; las rutas originales se conservan dentro de `files/` y se omiten los enlaces. Los datos contienen secretos: revísalos antes de copiar nada sobre un servidor en funcionamiento.

</details>

<a id="restore-clients"></a>

### Restaurar clientes y suscripciones

Tras instalar el proyecto en un VPS nuevo o reinstalado, abre **3 — Backups → 4 — Restore clients and subscriptions**. Selecciona un archivo normal de Backup v3 por su número o introduce la ruta absoluta. Introduce las credenciales del panel nuevo y el código 2FA si está activo. Se importan los datos de usuarios en la instalación actual sin sustituir todo el entorno.

Del archivo se recuperan identificadores, credenciales, estado, límites, caducidad, contadores compatibles y rutas compartidas RAW y JSON. Los clientes reciben todas las conexiones locales activas compatibles. El dominio, los certificados, la configuración de las conexiones y el resto de la infraestructura proceden de la instalación actual. El panel asigna las direcciones de AmneziaWG desde la subred actual. No se importan las conexiones de entrada personalizadas, las asignaciones individuales de clientes, las conexiones de salida, las reglas de enrutamiento, los balanceadores ni otros ajustes del servidor; vuelve a crear los que necesites.

Las URL de suscripción anteriores siguen siendo válidas tras una importación correcta si conservas el dominio del panel y los tipos de suscripción correspondientes. Si cambia la IP, apunta el dominio al nuevo VPS mediante DNS. Los enlaces emitidos por la instalación nueva con rutas distintas pueden dejar de funcionar. Actualiza las suscripciones para cargar la nueva configuración; los enlaces de conexiones individuales pueden cambiar.

Si coincide el correo o el identificador de suscripción, se conserva el registro existente y se omite el cliente del archivo. También se omiten los identificadores vacíos o compartidos por varios registros del archivo. `PARTIAL` indica que se aplicaron las rutas y hubo clientes omitidos, registros incompletos o comprobaciones sin confirmar. Revisa clientes, límites, caducidad y conexiones en 3x-ui.

[Transferir clientes](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients) · [Migrar desde 2.x](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall)

<a id="cascade"></a>

## 🔗 Cascada entre dos servidores

<p align="center">
<img src="docs-site/assets/readme/cascade-routing-en.png" width="900" alt="Enrutamiento predeterminado: línea naranja continua por el VPS de salida; línea azul discontinua directamente a recursos rusos.">
<br><sub>Enrutamiento predeterminado: línea naranja continua por el VPS de salida; línea azul discontinua directamente a recursos rusos.</sub>
</p>

La cascada conecta dos VPS con 3X-UI AUTO NGINX: tus dispositivos se conectan al servidor de entrada y acceden a internet a través del servidor de salida. Puede ser útil si tienes problemas para conectarte a un VPS o necesitas salir a internet a través de un servidor en otro país.

Los sitios web rusos y las direcciones IP rusas se abren directamente desde el servidor de entrada. Después de configurar la cascada, puedes desactivar este comportamiento en las reglas de enrutamiento del VPS de entrada. El tráfico que no coincida con reglas anteriores pasa por el servidor de salida.

La configuración se realiza desde **5 — Cascade** en el menú principal, sin editar archivos manualmente.

- **WARP:** no es compatible con el servidor de entrada. Si está configurado, elimina su conexión de salida y sus reglas desde el panel 3X-UI antes de conectar. En el servidor de salida sí se permite.
- **AmneziaWG:** estas conexiones no pasan por el servidor de salida.
- **Reglas de enrutamiento:** las reglas anteriores pueden enviar parte del tráfico por otra ruta. El gestor te avisará antes de conectar.
- **Salida no disponible:** el tráfico encaminado por ella dejará de funcionar hasta que vuelva a estar disponible, salvo que hayas configurado un balanceador con una salida de reserva.
- **QUIC por Vision:** UDP/443 no pasa por esta cascada.
- **Cambio de dominios:** si cambias los dominios del VPS de salida, deberás volver a conectarlo desde el de entrada.

| Tu objetivo | Guía |
| --- | --- |
| Conectar dos VPS | [Cascada](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) |
| Añadir otro servidor mediante REALITY o XHTTP | [Añadir otro servidor mediante REALITY o XHTTP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/import-reality/) |
| Elegir rutas para sitios, clientes y entradas | [Elegir rutas para sitios, clientes y entradas](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/routing/) |
| Cambiar a una salida de reserva si falla la principal | [Cambiar a una salida de reserva si falla la principal](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/) |

<details>
<summary><strong>Cómo configurar la cascada, comprobar el estado y desconectarla</strong></summary>

### Qué necesitas

Guarda un Backup de cada VPS fuera del servidor antes de realizar cambios. Descarga el [gestor estable actual](#download-manager) en ambos servidores como root.

- Dos VPS con instalaciones operativas de 3X-UI AUTO NGINX.
- El usuario y la contraseña del panel 3X-UI de cada servidor.
- El instalador actual con la opción **5 — Cascade**.
- No debe haber WARP configurado en el servidor de entrada (puedes quitarlo manualmente).

### 1. Crear la clave en el servidor de salida

Ejecuta el instalador actual en el VPS que usarás para acceder a internet.

Selecciona **5 — Cascade → 1 — Create key (exit server)**.

Introduce el usuario y la contraseña del panel 3X-UI. Se escriben de forma oculta y no se guardan. El gestor crea un cliente llamado `cascade` en la conexión REALITY existente y muestra un enlace de clave que empieza por `vless://`.

Copia ese enlace. Lo necesitarás en el segundo servidor.

**No publiques el enlace de clave:** permite conectarse con ese cliente.

### 2. Conectar el servidor de entrada

Ejecuta el instalador actual en el VPS al que se conectan tus dispositivos.

Selecciona **5 — Cascade → 2 — Connect exit server (entry server)**.

Introduce el usuario y la contraseña del panel 3X-UI (tampoco se guardan) y pega el enlace de la primera etapa. Al pegarlo, el enlace se ve en la terminal, pero no se guarda.

El gestor prueba primero la conexión con el servidor de salida. Si funciona, añade una conexión de salida `cascade-exit` y tres reglas de enrutamiento `CASCADE`.

Los sitios y las IP de Rusia se abren directamente desde el servidor de entrada, salvo que desactives esas reglas después. El resto del tráfico correspondiente pasa por el servidor de salida.

**Al aplicar los cambios, las conexiones de todos los usuarios pueden interrumpirse unos segundos.** Si una comprobación falla, el gestor intenta recuperar la configuración anterior e informa del resultado.

Los clientes y las suscripciones existentes siguen utilizándose. No hace falta crear perfiles exclusivos para la cascada.

### 3. Comprobar el estado

En cada VPS, abre **5 — Cascade → 3 — Status**.

El gestor pedirá el usuario y la contraseña del panel, como en las demás operaciones.

Mostrará si están configurados los roles de entrada y salida en ese servidor y si Xray está funcionando. La comprobación no cambia ajustes.

Después, comprueba la IP pública desde un dispositivo conectado al VPS de entrada.

### 4. Desconectar la cascada

Desactiva primero la función de entrada con **5 — Cascade → 4 — Disable** en el VPS de entrada. Elimina el cliente de salida solo si ningún otro servidor de entrada lo utiliza. Si un balanceador depende de `cascade-exit`, elimina primero esa dependencia según la [guía del balanceador](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/).

**En el servidor de entrada**, el gestor propone eliminar `cascade-exit` y las tres reglas `CASCADE`. Las demás conexiones y reglas del panel se conservan.

**En el servidor de salida**, solo se elimina el cliente `cascade`. Los servidores de entrada que usan su clave ya no podrán enviar tráfico por esa salida.

Cada eliminación requiere una confirmación independiente. Al aplicar los cambios en el servidor de entrada, las conexiones pueden interrumpirse brevemente.

### Qué debes saber

- **Cambio de dominios:** si cambias los dominios del VPS de salida, deberás volver a conectarlo desde el de entrada.

### Copias de seguridad

Backup v3 guarda la configuración de la cascada. Al restaurar una copia en el servidor de entrada, se conservan sus ajustes junto con los demás datos de 3X-UI. Update también conserva la cascada; tras una instalación nueva con importación solo de clientes, vuelve a configurarla.

</details>

<a id="-security"></a>

<a id="security"></a>

## 🔐 Seguridad

Las interfaces de servicio no se exponen directamente a internet: el panel, las suscripciones y los servicios adicionales pasan por nginx y HTTPS y los puertos internos siguen siendo locales. El único puerto de servicio adicional es el 853, y solo si activas DNS-over-TLS (DoT). Los puertos de las conexiones de tus dispositivos están abiertos por naturaleza: TCP y UDP 443, además de UDP 8443 si eliges AmneziaWG.

**¿No sabes cómo proteger tu VPS?** Puedes activar la seguridad avanzada durante la instalación para configurar protección SSH contra ataques de fuerza bruta, DNS cifrado y actualizaciones de seguridad. Antes, consulta los detalles y el horario de reinicios nocturnos en **Inicio rápido**.

**Importante:** protege también el acceso al servidor. Usa claves SSH y comprueba que funcionan antes de desactivar la autenticación por contraseña. El instalador no la desactiva automáticamente.

[Guía de seguridad del VPS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

- [Configurar claves SSH](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-keys/)
- [Desactivar el acceso SSH por contraseña](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-password/)

### DNS personal

Tu propio DNS para bloquear anuncios y rastreadores, administrar clientes y cifrar consultas. Los dispositivos pueden utilizar DoH o DoT opcional (por ejemplo, «DNS privado» de Android).

AdGuard Home es independiente del DNS del sistema del VPS. Instalarlo no hace que el VPS, Xray o las aplicaciones cliente lo utilicen automáticamente. Configura el DNS en el dispositivo o aplicación que quieras utilizar y comprueba el registro de consultas de AdGuard Home.

La ruta DoH aleatoria basta para uso personal si no hay una lista de clientes permitidos configurada. Mantén la URL en privado: una ruta aleatoria es más difícil de adivinar, pero no es autenticación.

**DoT y clientes permitidos:** DoT no transmite ClientID. Si activas la lista y usas DoT, añade `127.0.0.1`; de lo contrario DoT deja de responder. Esto permite usar DoT a cualquiera que conozca la dirección del servidor.

[Configurar DNS personal y DNS privado de Android](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/) · [DoH en Happ](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh)

<a id="telegram-web-proxy-manager"></a>

<a id="telemt-web-manager"></a>

## ✈️ Telegram Web Proxy Manager

[Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager) es un proyecto independiente para crear tu propio Telegram WEB Proxy con HTTPS, un sitio de camuflaje y actualizaciones con posibilidad de reversión.

**TWPM no forma parte de la instalación básica de 3X-UI.** La opción 4 del menú principal permite abrirlo o iniciar su instalación por separado tras confirmarla. Ambos proyectos se administran de manera independiente.

Telegram Web Proxy Manager se instala en Ubuntu 24.04 y 26.04.

TWPM utiliza Telemt con HTTPS real, su propio dominio y la misma instancia de Nginx. También puedes configurar su tráfico de salida mediante SOCKS5 usando una cascada existente. Haz las copias de TWPM por separado: sus datos no están incluidos en Backup v3 del proyecto.

- [Instalación normal en un VPS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#direct-install)
- [Instalación en un VPS ruso con salida en otro país](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#cascade-socks)

<a id="-technical-details-and-compatibility"></a>
<a id="technical-details-and-compatibility"></a>
<a id="️-technical-details-and-compatibility"></a>

<a id="technical-details"></a>

## ⚙️ Detalles técnicos y compatibilidad

- **Sistemas:** Ubuntu 24.04, Ubuntu 26.04 y Debian 13.
- **UFW:** permite 80/tcp, 443/tcp y 443/udp (8443/udp al seleccionar AmneziaWG y 853/tcp al seleccionar DoT). Durante Installation, UFW solo se activa después de comprobar el acceso SSH; si no es seguro hacerlo, permanece desactivado y se muestra una advertencia. Después de Restore, el gestor puede activarlo **solo si se solicita expresamente** y se superan las comprobaciones de seguridad. El comando `x-ui-backup restore` no activa UFW.
- **Certificados:** Let's Encrypt con webroot y `certbot.timer` renuevan los certificados automáticamente sin detener nginx.

- **Versión de 3x-ui:** el instalador usa la versión más reciente verificada para la configuración del proyecto, que puede no coincidir con la última del proyecto original. En instalaciones compatibles, usa Update para obtener las versiones verificadas de 3x-ui y Xray. Un panel más reciente que la versión verificada del gestor descargado puede bloquear Update; se conserva un núcleo Xray de versión igual o posterior. También puedes elegir otra versión estable con `-version <tag>` (mínimo v3.8.0); se mostrará una advertencia si no se ha verificado la compatibilidad.

<a id="-credits--origins"></a>
<a id="credits--origins"></a>

## 🤝 Créditos y origen

Este proyecto parte de [3x-ui-pro](https://github.com/mozaroc/3x-ui-pro) de mozaroc. Ese repositorio surgió de un fork de [x-ui-pro](https://github.com/mozaroc/x-ui-pro) y se remonta al [x-ui-pro](https://github.com/GFW4Fun/x-ui-pro) original de GFW4Fun. Actualmente se desarrolla de forma independiente. Desde la creación del fork se han rediseñado considerablemente el enrutamiento nginx/SNI y la configuración XHTTP, así como la emisión y renovación automática de certificados TLS. También se ha incorporado Backup / Restore v3 con recuperación y reversión, se ha añadido Hysteria2 sobre UDP/443 y se han corregido problemas de seguridad identificados. También se ha incorporado la actualización sin reinstalación con conservación de datos y reversión verificada.

El panel oficial procede de [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui). Los autores de los componentes de terceros conservan sus derechos y licencias.

Las contribuciones originales y modificaciones de xPROMSx se distribuyen bajo [GNU GPL-3.0-only](LICENSE). Copyright (C) 2026 xPROMSx contributors. Esta licencia solo cubre los derechos que nos corresponden sobre esos materiales; no cambia la licencia del código heredado ni significa que todo el repositorio esté sujeto a GPL. Consulta el [alcance de la licencia y los avisos de terceros](THIRD_PARTY_NOTICES.md).

**Si quieres reutilizar nuestro código.** No tienes que hacer nada para instalar y usar este proyecto; sigue siendo gratuito. Si publicas tu propia versión o incorporas nuestro código a otro proyecto, conserva el crédito `© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx` en el README y, si tu proyecto incluye un instalador interactivo, en su pantalla de inicio o menú principal. Indica claramente que has modificado la versión y no presentes nuestro trabajo como si fuera tuyo. Condiciones completas: [docs/NOTICE.md](docs/NOTICE.md).

Si quieres distribuir, traducir o adaptar nuestros artículos, consulta las [Condiciones de uso de los materiales del proyecto](https://xpromsx.github.io/3x-ui-auto-nginx/en/terms/).

<a id="windows-flag-emojis"></a>

## 🖥️ Banderas de países en Windows 11

Si al abrir el panel de **3x-ui** en **Chrome, Edge o Brave** con Windows 11 aparecen códigos de dos letras (`FI`, `DE`, `US`) en lugar de las banderas, puedes utilizar nuestro pequeño proyecto [**Flag Emojis Windows Installer**](https://github.com/xPROMSx/flag-emojis-windows-installer). Permite mostrar las banderas, conserva la fuente original de Windows y ofrece la posibilidad de revertir los cambios.

<a id="-support-development"></a>
<a id="️-support-development"></a>

## 💎 VPS PREMIUM MANAGER

Gestiona tu VPS desde un solo menú. VPS PREMIUM MANAGER reúne 3X-UI AUTO NGINX, XRAY AUTO LITE y Telegram Web Proxy Manager.

- Funciones exclusivas de Premium
- Acceso anticipado a las actualizaciones principales
- Comunidad privada y soporte técnico
- Participación en la elección de las próximas funciones

Puedes seguir usando las versiones independientes gratis y sin suscripción.

[**Descubre VPS PREMIUM MANAGER**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/)

<a id="support-development"></a>

## ❤️ Apoya el desarrollo

Si este proyecto te resulta útil, puedes apoyar voluntariamente su desarrollo continuo. El proyecto y todas sus funciones siguen siendo gratuitos y de código abierto, independientemente de las donaciones.

Tribute admite tarjetas Visa y Mastercard. CloudTips es una alternativa para usuarios de bancos rusos. Las donaciones ayudan a pagar VPS de pruebas, desarrollar funciones y mantener las guías actualizadas.

<div align="center">

[![Donar mediante Tribute](https://img.shields.io/badge/Donar%20mediante%20Tribute-EA4AAA?style=for-the-badge)](https://web.tribute.tg/d/S0p)
[![Donar en Telegram](https://img.shields.io/badge/Donar%20en%20Telegram-356FA8?style=for-the-badge)](https://t.me/tribute/app?startapp=dS0p)
[![Todas las formas de apoyar](https://img.shields.io/badge/Todas%20las%20formas%20de%20apoyar-355A78?style=for-the-badge)](docs/SUPPORT_ES.md)

</div>

- **🌍 Internacional:** [Apoyar mediante Tribute (tarjeta bancaria)](https://web.tribute.tg/d/S0p)
- **🇷🇺 Rusia:** [Apoyar mediante SBP / Mir (aplicación bancaria)](https://pay.cloudtips.ru/p/9f240c8b)
- **Criptomonedas:** [USDT, USDC, GRAM, Bitcoin](docs/SUPPORT_ES.md#cryptocurrency).

[Apoyar el proyecto en el sitio en inglés](https://xpromsx.github.io/3x-ui-auto-nginx/en/support/)

⭐ Si este instalador te ha resultado útil, puedes darle una [estrella en GitHub](https://github.com/xPROMSx/3x-ui-auto-nginx) para ayudar a otros a descubrirlo.

<div align="center">

**Dos dominios. Unos minutos. Tu propio servidor 3x-ui / Xray.**

[Instalar](#installation) · [Actualizar](#installation-vs-update) · [Documentación](https://xpromsx.github.io/3x-ui-auto-nginx/en/) · [Versiones](https://github.com/xPROMSx/3x-ui-auto-nginx/releases) · [Incidencias](https://github.com/xPROMSx/3x-ui-auto-nginx/issues)

</div>
