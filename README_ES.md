<a id="automated-deployment-of-3x-ui--xray-core-on-your-own-vps"></a>
<a id="3x-ui-auto-nginx"></a>
<a id="-por-dónde-empezar"></a>

<p align="center">
<a href="README.md"><img src="docs-site/assets/readme/horizon/tab-ru.png" width="95" alt="Русский"></a><a href="README_EN.md"><img src="docs-site/assets/readme/horizon/lang-en.png" width="85" alt="English"></a><a href="README_ZH_CN.md"><img src="docs-site/assets/readme/horizon/lang-zh.png" width="90" alt="简体中文"></a><a href="#3x-ui-auto-nginx"><img src="docs-site/assets/readme/horizon/tab-es.png" width="80" alt="Español"></a><a href="README_TR.md"><img src="docs-site/assets/readme/horizon/lang-tr.png" width="69" alt="Türkçe"></a><a href="README_AR.md"><img src="docs-site/assets/readme/horizon/lang-ar.png" width="62" alt="العربية"></a><a href="README_FA.md"><img src="docs-site/assets/readme/horizon/lang-fa.png" width="61" alt="فارسی"></a>
</p>

<h1 align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/start/"><picture><source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-cover-mobile.png" /><img src="docs-site/assets/readme/horizon/en-cover.png" width="100%" alt="3X-UI AUTO NGINX. Your own proxy on your VPS. Installation guide"></picture></a><br>
<a href="https://github.com/xPROMSx/3x-ui-auto-nginx/releases"><img src="https://img.shields.io/github/downloads/xPROMSx/3x-ui-auto-nginx/total?label=Downloads&amp;style=flat&amp;labelColor=102f2c&amp;color=00745e" width="134" alt="Downloads"></a> <a href="https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest"><img src="https://img.shields.io/github/v/release/xPROMSx/3x-ui-auto-nginx?label=Release&amp;style=flat&amp;labelColor=102f2c&amp;color=195a53" width="128" alt="Release"></a>
</h1>

<p align="center">
<a href="#installation"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-start-phone.png" /><img src="docs-site/assets/readme/horizon/en-start.png" width="50%" alt="Install on a fresh VPS"></picture></a><a href="#installation-vs-update"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-maintain-phone.png" /><img src="docs-site/assets/readme/horizon/en-maintain.png" width="50%" alt="Maintain an existing VPS"></picture></a><br>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-guides-phone.png" /><img src="docs-site/assets/readme/horizon/en-guides.png" width="33.3333%" alt="Documentation"></picture></a><a href="https://t.me/promsdev"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/telegram-phone.png" /><img src="docs-site/assets/readme/horizon/telegram.png" width="33.3333%" alt="Telegram"></picture></a><a href="#support-development"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-help-phone.png" /><img src="docs-site/assets/readme/horizon/en-help.png" width="33.3333%" alt="Support the project"></picture></a>
</p>

<a id="-why-this-project"></a>
<a id="despliegue-automático-de-3x-ui--xray-core-en-tu-propio-vps"></a>
<a id="instalación-automática-de-3x-ui-y-xray-en-tu-vps-con-nginx"></a>
<a id="-por-qué-elegir-este-proyecto"></a>
<a id="why-this-project"></a>

<a id="una-suscripción-tres-formas-de-conectarte"></a>

## Tu propio proxy en un VPS con el panel 3X-UI

El gestor gratuito **AUTO NGINX** instala y configura 3X-UI, Xray, Nginx y HTTPS. Con un solo enlace de suscripción puedes elegir entre tres perfiles: **VLESS REALITY**, **XHTTP** y **Hysteria2**.

**¿Necesitas más opciones?** Durante la instalación puedes añadir **AmneziaWG 3.1**, **XTLS Vision**, **VLESS WebSocket**, **Trojan gRPC** y un perfil de **XHTTP para CDN** preconfigurado con solicitudes GET y cifrado adicional VLESS ML-KEM-768.

[Ver protocolos y opciones de conexión ↗](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<p align="center">
<a href="#cover-sites"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-wall-phone.png" /><img src="docs-site/assets/readme/horizon/en-wall.png" width="50%" alt="Cover sites. 2,592 design and content options"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-tower-phone.png" /><img src="docs-site/assets/readme/horizon/en-tower.png" width="50%" alt="VPS security. HTTPS, UFW and rate limits"></picture></a><br>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-bridge-phone.png" /><img src="docs-site/assets/readme/horizon/en-bridge.png" width="50%" alt="Cascade. Link two servers and choose a route"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-globe-phone.png" /><img src="docs-site/assets/readme/horizon/en-globe.png" width="50%" alt="Personal DNS with AdGuard Home"></picture></a>
</p>

<a id="qué-obtienes"></a>

<details>
<summary><strong>¿Qué más puedes hacer con AUTO NGINX?</strong></summary>

En 3X-UI puedes añadir usuarios y fijar límites de tráfico y fechas de vencimiento. Cuando habilites nuevas conexiones, los usuarios las verán al actualizar su suscripción en la aplicación.

El menú de AUTO NGINX te permite cambiar dominios sin reinstalar, [crear copias de seguridad](#backup--restore) y abrir [Telegram Web Proxy Manager](#telegram-web-proxy-manager).

</details>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo">
  <picture>
    <source media="(max-width: 680px)" srcset="docs-site/assets/readme/vpm-en-dark-mobile.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs-site/assets/readme/vpm-en-light.png" />
    <img src="docs-site/assets/readme/vpm-en-dark.png" width="100%" alt="Try VPS PREMIUM MANAGER in your browser">
  </picture>
</a>
</p>

<a id="installation"></a>
<a id="-inicio-rápido"></a>
<a id="-quick-start"></a>
<a id="quick-start"></a>

## <img src="docs-site/assets/readme/horizon/chapter-install.png" width="32" alt=""> Instalar en un VPS nuevo

Necesitas **un dominio** y **un VPS limpio** con Ubuntu 24.04, Ubuntu 26.04 o Debian 13 para amd64 (x86_64). Si empiezas de cero, consulta [cómo elegir un VPS y configurar el dominio](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/vps-domain/). Las guías y el menú que usamos aquí están en inglés.

1. Apunta dos subdominios a la IP del servidor. Por ejemplo, `panel.example.com` para el panel y las suscripciones y `edge.example.com` para REALITY. También puedes usar dos dominios distintos.
2. Si tu proveedor filtra el tráfico entrante, abre los puertos TCP 80 y 443 y el UDP 443. [Ver todos los requisitos](#technical-details).
3. [Conéctate al VPS por SSH](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-ssh) como `root`. Si tu usuario tiene permisos de sudo, ejecuta `sudo -i` en el servidor.

**Ejecuta este comando en la terminal del VPS.** El gestor te pedirá que elijas el idioma.

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

> [!CAUTION]
> **Si ya usas AUTO NGINX, ve a [mantenimiento del servidor](#installation-vs-update).** Al confirmar la reinstalación se borrarán la configuración del proyecto y la base de datos de 3X-UI.

En un VPS nuevo, elige **1. English** y luego **1. Installation**. Para conectarte enseguida, responde `Y` cuando se te pregunte si quieres crear un cliente y una suscripción. Deja la terminal abierta hasta que aparezca el informe final.

<a id="installation-options"></a>
<a id="opciones-de-instalación"></a>
<a id="1--dominio-del-panel-3x-ui"></a>
<a id="2-️-dominio-de-vless-reality"></a>
<a id="3--seguridad-avanzada-del-vps"></a>
<a id="5--sitios-rusos-a-través-de-cloudflare-warp"></a>
<a id="7--creación-automática-del-cliente-y-la-suscripción"></a>
<a id="8--creación-automática-del-cliente-y-la-suscripción"></a>
<a id="8--automatic-client-and-subscription"></a>

<details>
<summary><strong>Cómo responder a las siete preguntas del instalador</strong></summary>

Para empezar con un solo VPS, usa estas opciones.

| Pregunta | Qué elegir |
| --- | --- |
| 1. Dominio del panel | El primer subdominio, por ejemplo `panel.example.com` |
| 2. Dominio de REALITY | El segundo subdominio, por ejemplo `edge.example.com` |
| 3. ¿Reforzar la seguridad? | `Y` activa Fail2ban, DNS cifrado y actualizaciones automáticas de seguridad. Si hace falta reiniciar, el VPS lo hará a las 04:38, hora del servidor, incluso con conexiones activas. |
| 4. ¿Añadir conexiones? | `N` conserva los tres perfiles básicos. [Ver perfiles adicionales](#connection-profiles). |
| 5. ¿Usar Cloudflare WARP? | Mantén `N` salvo que quieras acceder a ciertos sitios rusos a través de Cloudflare. **Elige `N` en el servidor de entrada de una cascada.** |
| 6. ¿Instalar AdGuard Home? | `N` si solo quieres el proxy. Para filtrar anuncios, elige `Y` y configura tu [DNS personal](#personal-dns). |
| 7. ¿Crear un cliente y una suscripción? | `Y` para obtener el enlace ahora. Elige `N` si vas a importar clientes de una copia. |

Si activas WARP, el instalador registra un dispositivo en Cloudflare y acepta sus condiciones. Algunos sitios podrían tardar más en cargar o dejar de funcionar.

</details>

Guarda en privado **la URL completa del panel, el usuario y la contraseña**, además del enlace de suscripción si creaste un cliente. Si el instalador te pide reiniciar el VPS, hazlo manualmente.

<a id="device-setup"></a>

### Conectar un teléfono o un ordenador

1. [Elige una aplicación para tu dispositivo](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/clients/). Importa el enlace de suscripción del informe de instalación.
2. Actualiza la suscripción, elige un perfil y activa la conexión.
3. Abre un sitio a través del proxy. Comprueba en 3X-UI que aumente el contador de tráfico del cliente.

<details>
<summary><strong>Dónde encontrar el panel y el enlace de suscripción</strong></summary>

Usa la URL completa del panel, incluida la ruta tras el dominio. Si ves una web convencional, comprueba la URL en **6. My server details**. Allí también encontrarás el nombre de usuario, pero no la contraseña.

Si aún no tienes un cliente, abre la lista de clientes de 3X-UI y añade uno. Escribe un nombre en **Email**, selecciona las conexiones entrantes que podrá usar y guarda los cambios.

Selecciona el cliente en la lista y abre sus enlaces de suscripción para copiar la URL.

</details>

<details>
<summary><strong>La instalación no termina o no puedo conectarme</strong></summary>

Si el informe indica `PARTIAL`, revisa **Core stack** y lee el aviso. Averigua la causa antes de volver a instalar. [Comprobar el resultado](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-check).

Si puedes abrir el panel, verifica que Xray esté activo. Actualiza la suscripción y prueba otro perfil. Revisa los dominios y puertos con la [guía de instalación](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/).

</details>

<a id="download-manager"></a>
<a id="un-gestor-para-administrar-el-servidor"></a>
<a id="-actualizar-o-migrar-a-una-versión-nueva"></a>
<a id="installation-vs-update"></a>

## <img src="docs-site/assets/readme/horizon/chapter-service.png" width="32" alt=""> Mantener un servidor en uso

Conéctate por SSH y ejecuta el comando como `root` para abrir la versión más reciente del menú. Abrir el gestor no cambia la configuración del servidor.

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

Elige **1. English**. **En un servidor en uso, omite la opción 1. Installation.** Confirmar la reinstalación borra la configuración del proyecto y la base de datos de 3X-UI.


<details>
<summary><strong>Qué hace cada opción de AUTO NGINX</strong></summary>

- **2. Change Domains** permite cambiar los dominios del panel y de REALITY.
- **3. Backups** sirve para [guardar la configuración o trasladar clientes](#backup--restore).
- **4. Telegram Web Proxy Manager** abre el [gestor del proxy de Telegram](#telegram-web-proxy-manager).
- **5. Cascade** permite [conectar dos VPS en cascada](#cascade).
- **6. My server details** muestra las direcciones de los servicios y los nombres de usuario.
- **7. VPS PREMIUM MANAGER** permite [preparar el traslado a VPM](#vps-premium-manager).

</details>

<a id="update-in-place"></a>
<a id="actualizar-el-proyecto"></a>
<a id="updating-the-project"></a>
<a id="actualizar-sin-reinstalar"></a>

<details>
<summary><strong>Actualizar el panel 3X-UI o el núcleo de Xray</strong></summary>

Primero [crea una copia de seguridad](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#create-backup) y guárdala fuera del VPS. La conexión puede interrumpirse brevemente.

- **Panel 3X-UI.** Ejecuta `x-ui` como `root` en la terminal del VPS y elige la opción para actualizar el panel.
- **Núcleo de Xray.** Entra en el panel web de 3X-UI y selecciona la versión del núcleo.

Actualiza un componente cada vez. Después de cada cambio, entra en el panel y abre un sitio con la conexión que ya usabas.

[Actualizar el panel y el núcleo](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#components) · [Si se interrumpe la actualización del proyecto](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#update-error)

</details>

<a id="change-domains"></a>
<a id="-cambiar-dominios"></a>

<details>
<summary><strong>Cambiar de dominio sin reinstalar</strong></summary>

Apunta el nuevo dominio al VPS y comprueba que el puerto TCP 80 esté abierto para emitir el certificado. En **2. Change Domains**, selecciona el dominio del panel, el de REALITY o ambos.

El gestor crea una copia y configura los certificados. Conserva los clientes y las estadísticas. Si cambias el dominio del panel, cambiarán las URL de suscripción. Revísalas en **6. My server details** y actualízalas en los dispositivos.

Si aparece `ROLLBACK_UNVERIFIED`, guarda la copia y los archivos de recuperación. Comprueba el estado del servidor antes de repetir el cambio.

[Cambiar dominios paso a paso](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/) · [Recuperación en caso de error](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/#domain-error)

</details>

<a id="backup--restore"></a>
<a id="backup-restore"></a>
<a id="-copias-de-seguridad-y-restauración"></a>
<a id="copias-de-seguridad"></a>
<a id="-backup--restore"></a>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-stone-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-stone.png" width="100%" alt="Backup and restore guide">
</picture></a>
</p>

Elige **3. Backups → 1. Create backup**. Cuando veas **Archive created and verified**, [copia el archivo a tu ordenador](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#download-backup). En el VPS, las copias se guardan en `/var/backups/x-ui/`. Contienen contraseñas y claves, así que protégelas.

<a id="restore-on-new-vps"></a>
<a id="restauración-en-un-vps-nuevo"></a>
<a id="recovery-on-a-new-vps"></a>

<details>
<summary><strong>Trasladar toda la instalación a otro VPS</strong></summary>

1. Prepara un VPS limpio con el mismo sistema operativo, versión y arquitectura. **No hace falta instalar AUTO NGINX antes.**
2. Sube tu archivo Backup v3 al nuevo VPS, [abre el gestor](#download-manager) y elige **3. Backups → 3. Restore backup**.
3. Revisa el sistema, la arquitectura y los componentes antes de confirmar. La restauración sustituye los datos del proyecto en el VPS de destino. Si el gestor espera a que terminen las actualizaciones del sistema, no reinicies el servidor.
4. Apunta los dominios a la nueva IP. Prueba el acceso al panel y la conexión desde tu dispositivo.

Si el VPS de destino ya tiene Telegram Web Proxy Manager, la restauración completa se bloquea. Haz una copia aparte del proxy de Telegram.

[Restauración completa](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore) · [Restaurar en el mismo VPS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#same-host-restore)

</details>

<a id="update-from-2x"></a>
<a id="restore-clients"></a>
<a id="migrar-desde-2x"></a>
<a id="restaurar-clientes-y-suscripciones"></a>

<details>
<summary><strong>Importar clientes a una instalación nueva de AUTO NGINX</strong></summary>

1. Guarda el archivo Backup v3 en tu ordenador. Conserva el dominio del panel y los tipos de suscripción para que sigan funcionando los enlaces.
2. Durante la [nueva instalación](#installation), responde `N` cuando se te pregunte si quieres crear el primer cliente. Sube el archivo al VPS.
3. Elige **3. Backups → 4. Restore clients and subscriptions**. Revisa el informe, las conexiones asignadas a cada cliente y los enlaces anteriores.

Los clientes recibirán todas las conexiones entrantes locales activas y compatibles. Revisa las asignaciones individuales en el panel. Vuelve a configurar las rutas y la cascada.

[Preparar la reinstalación](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall) · [Importar clientes paso a paso](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients)

</details>

[Trasladar clientes a VPM →](#vps-premium-manager)

<a id="cascade"></a>
<a id="-cascada-entre-dos-servidores"></a>
<a id="qué-necesitas"></a>
<a id="1-crear-la-clave-en-el-servidor-de-salida"></a>
<a id="2-conectar-el-servidor-de-entrada"></a>
<a id="3-comprobar-el-estado"></a>
<a id="4-desconectar-la-cascada"></a>
<a id="qué-debes-saber"></a>

## <img src="docs-site/assets/readme/horizon/chapter-routes.png" width="32" alt=""> Dos VPS en cascada

<p align="center">
<picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-paths-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-paths.png" width="100%" alt="Traffic to Russian sites goes directly from the entry VPS. Other eligible traffic goes through the exit VPS.">
</picture>
</p>

Tu dispositivo se conecta al primer VPS. Por defecto, este accede directamente a los sitios rusos y envía el resto del tráfico de la cascada a través del segundo VPS.

Desactiva WARP en el **VPS de entrada**. Puedes dejarlo activo en el de salida.

<details>
<summary><strong>Conectar los servidores y comprobar la ruta</strong></summary>


Comprueba el acceso a los dos paneles 3X-UI y haz una copia de cada servidor. En ambos VPS, [abre el gestor](#installation-vs-update) y elige **5. Cascade**.

1. En el VPS de salida, elige **1. Create key (exit server)**. Copia el enlace `vless://` y guárdalo en privado. Da acceso a la conexión.
2. En el de entrada, elige **2. Connect exit server (entry server)** y pega el enlace. La conexión puede cortarse unos instantes.
3. Abre **3. Status** en ambos servidores. Conéctate al VPS de entrada y comprueba tu IP pública en un sitio que deba pasar por el de salida.

**Antes de desconectar**, [retira la cascada del balanceador](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/) si usas uno. Elige **4. Disable** en el servidor de entrada. Desactívala en el de salida solo cuando ningún otro servidor lo utilice.

AmneziaWG queda fuera de la cascada. Las reglas personalizadas pueden cambiar la ruta. La conmutación automática requiere una salida de respaldo y un balanceador.

[Configurar la cascada](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) · [Rutas](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/routing/) · [Otra salida](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/import-reality/)

</details>

<a id="services"></a>

## <img src="docs-site/assets/readme/horizon/chapter-network.png" width="32" alt=""> Conexiones y servicios

<a id="-connection-profiles"></a>
<a id="4--conexiones-adicionales"></a>
<a id="41-websocket-y-trojan-grpc"></a>
<a id="44--vless--xhttp-para-cdn"></a>
<a id="-perfiles-de-conexión"></a>
<a id="suscripciones"></a>
<a id="connection-profiles"></a>
<a id="4--vless-xtls-vision"></a>
<a id="42--vless-xtls-vision"></a>
<a id="42-vless-xtls-vision"></a>
<a id="5--amnezia-wg"></a>
<a id="43--amnezia-wg"></a>
<a id="43-amnezia-wg"></a>
<a id="xhttp-cdn"></a>
<a id="warp-ru"></a>
<a id="7--automatic-client-and-subscription"></a>
<a id="subscriptions"></a>

<details>
<summary><strong>Elegir perfiles adicionales</strong></summary>

Con **VLESS REALITY, VLESS XHTTP y Hysteria2** tienes lo necesario para empezar. Si cambias los perfiles en el panel, actualiza la suscripción en la aplicación.

| Perfil opcional | Requisitos |
| --- | --- |
| VLESS WebSocket y Trojan gRPC | Se activan juntos durante la instalación |
| VLESS XTLS Vision | Un tercer dominio que apunte al VPS |
| AmneziaWG 3.1 | Un cliente aparte en el panel y el puerto UDP 8443 abierto |
| XHTTP para CDN | Configura el servicio con tu proveedor de CDN. El perfil se crea desactivado. Actívalo y asígnalo al cliente. |

**Desactiva en el panel** las conexiones predefinidas que no uses. Conserva las conexiones y sus registros Host para los cambios de dominio.

[Perfiles y WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/) · [Qué puedes cambiar en el panel](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes)

</details>

<a id="cover-sites"></a>
<a id="-sitios-de-camuflaje-y-http3"></a>
<a id="1--3x-ui-panel-domain"></a>
<a id="2--vless-reality-domain"></a>
<a id="2-️-vless-reality-domain"></a>

<details>
<summary><strong>Sitios de cobertura en los dominios del panel y de REALITY</strong></summary>

Al abrir cada dominio verás un sitio distinto con varias páginas, ilustraciones y navegación. El instalador elige entre 2592 combinaciones de texto y diseño.

El dominio de REALITY muestra el mismo sitio por HTTPS y HTTP/3. Para entrar en el panel, usa la URL completa de **6. My server details**.

Nginx limita la frecuencia de las solicitudes a las páginas públicas. El límite no afecta al proxy, al panel ni a las suscripciones.

</details>

<a id="nodes"></a>
<a id="-gestionar-varios-vps-mediante-nodos-de-3x-ui"></a>

<details>
<summary><strong>Gestionar varios VPS desde un panel</strong></summary>

[Añade los demás servidores como nodos de 3X-UI](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/nodes/) para gestionar clientes y agrupar conexiones de varios VPS en una suscripción. No hace falta una cascada.

Comprueba que los perfiles nuevos funcionan en la aplicación antes de desactivar los anteriores.

</details>

<a id="personal-dns"></a>
<a id="6-️-adguard-home--dns-over-https-y-dns-over-tls"></a>
<a id="dns-personal"></a>
<a id="7--adguard-home--dns-over-https"></a>
<a id="6--adguard-home--dns-over-https"></a>
<a id="61-dns-over-tls-dot"></a>

<details>
<summary><strong>DNS personal con AdGuard Home</strong></summary>

Activa AdGuard Home al instalar para filtrar anuncios. Guarda la contraseña del panel y tu URL de DNS-over-HTTPS (DoH). Introduce la URL en los ajustes del dispositivo o de la aplicación. No la compartas.

Para el DNS privado de Android puedes activar DNS-over-TLS (DoT). Se abrirá el puerto TCP 853. **Cualquiera que conozca la dirección del servidor podrá enviar consultas.** Deja DoT desactivado si solo usas DoH.

[Configurar AdGuard Home](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/) · [DoH en Happ](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh) · [DNS privado en Android](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#device-dot)

</details>

<a id="telemt-web-manager"></a>
<a id="telegram-web-proxy-manager"></a>
<a id="️-telegram-web-proxy-manager"></a>

<details>
<summary><strong>Configurar un proxy de Telegram</strong></summary>

En Ubuntu 24.04 o 26.04, instala primero AUTO NGINX. Elige **4. Telegram Web Proxy Manager** en el menú principal y confirma la instalación de la última versión estable de [Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager).

Guarda por separado la configuración del proxy de Telegram. La copia de AUTO NGINX no la incluye.

[Instalación estándar](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#direct-install) · [VPS en Rusia con salida en otro país](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#cascade-socks)

</details>

<a id="windows-flag-emojis"></a>
<a id="️-banderas-de-países-en-windows-11"></a>

<details>
<summary><strong>Mostrar banderas en Windows 11</strong></summary>

Si Chrome, Edge o Brave muestra `FI` o `DE` en lugar de banderas, usa [Flag Emojis Windows Installer](https://github.com/xPROMSx/flag-emojis-windows-installer). Podrás restaurar la fuente original.

</details>

<a id="-security"></a>
<a id="-seguridad"></a>
<a id="security"></a>
<a id="3--enhanced-vps-security"></a>

## <img src="docs-site/assets/readme/horizon/chapter-security.png" width="32" alt=""> Seguridad y acceso por SSH

AUTO NGINX configura HTTPS y la renovación automática de certificados. Tú eliges cómo acceder por SSH.

1. [Configura el acceso con clave SSH](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-keys/).
2. Mantén abierta la sesión actual. Prueba la clave en otra ventana de la terminal.
3. Si funciona y ya no necesitas la contraseña, [desactiva el acceso por contraseña](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-password/).

<a id="technical-details"></a>
<a id="️-detalles-técnicos-y-compatibilidad"></a>
<a id="-technical-details-and-compatibility"></a>
<a id="technical-details-and-compatibility"></a>
<a id="️-technical-details-and-compatibility"></a>

<details>
<summary><strong>Requisitos, puertos y protección del servidor</strong></summary>

- **Sistema.** Ubuntu 24.04, Ubuntu 26.04 o Debian 13 para amd64 (x86_64).
- **Puertos.** Abre TCP 80 y 443 y UDP 443. Si tu proveedor filtra el tráfico, abre también UDP 8443 para AmneziaWG o TCP 853 para DoT si los usas.
- **Cortafuegos.** Antes de activar UFW, el instalador comprueba el acceso SSH. Si no puede confirmar que lo conservarás, te avisa y deja UFW desactivado.
- **Protección adicional.** Puedes activar Fail2ban, DNS cifrado para el VPS y actualizaciones automáticas de seguridad. Un reinicio puede interrumpir conexiones activas.

[Más información sobre seguridad](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

</details>

<details>
<summary><strong>Guías de AUTO NGINX en inglés</strong></summary>

- [Primera instalación y dominios](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/)
- [Mantenimiento del servidor](#installation-vs-update)
- [Conectar un teléfono o un ordenador](#device-setup)
- [Copias de seguridad y traslado de clientes](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/)
- [Instalar el proxy de Telegram](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/)
- [Pasar a VPM y trasladar clientes](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/)
- [Todas las guías de AUTO NGINX y 3X-UI](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/)

</details>

<a id="-vps-premium-manager"></a>
<a id="vps-premium-manager"></a>

## <img src="docs-site/assets/readme/horizon/chapter-premium.png" width="32" alt=""> Pasar de AUTO NGINX a VPM

**VPS PREMIUM MANAGER** reúne la gestión de proxies y DNS en un solo menú. Puedes actualizar 3X-UI y Xray por separado, crear enlaces personales para el proxy de Telegram y guardar todas las aplicaciones en un archivo. VPM requiere una suscripción de pago.

[Comparar con AUTO](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#compare) · [Probar en el navegador](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo)

<a id="transfer-to-vpm"></a>

### Conservar los enlaces de suscripción

Importa los clientes de tu copia de AUTO NGINX al instalar 3X-UI en VPM. Se conservan los plazos de acceso y los límites de tráfico. Si apuntas el mismo dominio del panel al VPS con VPM, bastará con que los usuarios actualicen la suscripción.

[**Cómo trasladar los clientes a VPM →**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#auto)

<details>
<summary><strong>Antes de migrar</strong></summary>

Necesitas una copia Backup v3 de AUTO NGINX 3.1.0 o posterior. En el menú actual, elige **7. VPS PREMIUM MANAGER → 1. Prepare to transfer clients from AUTO NGINX**. Guarda el archivo en tu ordenador.

Prepara un VPS limpio con Ubuntu 24.04 o 26.04 para amd64, una IPv4 pública, acceso al DNS del dominio y conexión SSH como `root`.

**Anota antes las restricciones individuales.** Al principio todos los clientes tendrán las mismas conexiones. Revisa las asignaciones, restablece los límites de acceso y vuelve a configurar la cascada y las rutas personalizadas.

Solo puedes importar clientes durante la instalación del panel. Con un segundo VPS puedes [probar la copia antes de cambiar el DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#check). Reinstalar Ubuntu en el VPS actual borra sus datos. Guarda antes la copia y los archivos necesarios en tu ordenador.

</details>

<a id="️-apoya-el-desarrollo"></a>
<a id="-support-development"></a>
<a id="support-development"></a>
<a id="️-support-development"></a>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/support/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-sail-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-sail.png" width="100%" alt="Support the project. Ways to donate">
</picture></a>
</p>

Tu aportación ayuda a pagar los servidores donde probamos cada versión antes de publicarla.

- **En Rusia**, usa [CloudTips](https://pay.cloudtips.ru/p/9f240c8b) con SBP, una tarjeta Mir o la aplicación de tu banco.
- **En otros países**, dona con tarjeta a través de [Tribute](https://web.tribute.tg/d/S0p).
- **En criptomonedas**, puedes enviar [USDT, USDC, GRAM o Bitcoin](docs/SUPPORT_ES.md#cryptocurrency).

También puedes [dar una estrella al proyecto en GitHub](https://github.com/xPROMSx/3x-ui-auto-nginx), compartirlo o [informar de un error](https://github.com/xPROMSx/3x-ui-auto-nginx/issues).

<a id="-credits--origins"></a>
<a id="-créditos-y-origen"></a>
<a id="credits--origins"></a>

<details>
<summary><strong>Créditos y licencias</strong></summary>

AUTO NGINX se desarrolla de forma independiente a partir de [mozaroc/3x-ui-pro](https://github.com/mozaroc/3x-ui-pro), que procede de [mozaroc/x-ui-pro](https://github.com/mozaroc/x-ui-pro) y del [GFW4Fun/x-ui-pro](https://github.com/GFW4Fun/x-ui-pro) original.

El panel oficial procede de [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui). Los autores de los componentes de terceros conservan sus derechos y licencias.

Las contribuciones originales y modificaciones de xPROMSx se distribuyen bajo [GNU GPL-3.0-only](LICENSE). Copyright (C) 2026 xPROMSx contributors. Esta licencia solo cubre los derechos que nos corresponden sobre esos materiales; no cambia la licencia del código heredado ni significa que todo el repositorio esté sujeto a GPL. Consulta el [alcance de la licencia y los avisos de terceros](THIRD_PARTY_NOTICES.md).

**Si quieres reutilizar nuestro código.** No tienes que hacer nada para instalar y usar este proyecto; sigue siendo gratuito. Si publicas tu propia versión o incorporas nuestro código a otro proyecto, conserva el crédito `© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx` en el README y, si tu proyecto incluye un instalador interactivo, en su pantalla de inicio o menú principal. Indica claramente que has modificado la versión y no presentes nuestro trabajo como si fuera tuyo. Condiciones completas: [docs/NOTICE.md](docs/NOTICE.md).

Si quieres distribuir, traducir o adaptar nuestros artículos, consulta las [Condiciones de uso de los materiales del proyecto](https://xpromsx.github.io/3x-ui-auto-nginx/en/terms/).

</details>

---

<div align="center">

[Instalación](#installation) · [Mantenimiento](#installation-vs-update) · [Documentación](https://xpromsx.github.io/3x-ui-auto-nginx/en/) · [Versiones](https://github.com/xPROMSx/3x-ui-auto-nginx/releases) · [Incidencias](https://github.com/xPROMSx/3x-ui-auto-nginx/issues) · [Volver arriba](#3x-ui-auto-nginx)

</div>
