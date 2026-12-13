<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README_EN.md) · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · [🇨🇳 简体中文](README_ZH_CN.md) · [🇪🇸 Español](README_ES.md) · 🇹🇷 **Türkçe**

<a id="automated-deployment-of-3x-ui--xray-core-on-your-own-vps"></a>
<a id="kendi-vps-sunucunuzda-otomatik-3x-ui--xray-core-kurulumu"></a>

<img src="docs-site/assets/readme/architecture-en.png" width="900" alt="Kendi VPS sunucunuzda nginx ile otomatik 3x-ui ve Xray kurulumu">

<h1 align="center">3X-UI AUTO NGINX</h1>

<a id="kendi-vps-sunucunuzda-nginx-ile-otomatik-3x-ui-ve-xray-kurulumu"></a>

<h2>Kendi VPS sunucunuzda otomatik 3x-ui ve Xray-core kurulumu</h2>

<p>VLESS REALITY · XHTTP · Hysteria2 · Nginx</p>

[![Kurulum](https://img.shields.io/badge/Kurulum-F57833?style=for-the-badge)](#installation)
[![Güncelleme](https://img.shields.io/badge/G%C3%BCncelleme-356FA8?style=for-the-badge)](#installation-vs-update)
[![Belgeler](https://img.shields.io/badge/Belgeler-7046A8?style=for-the-badge)](https://xpromsx.github.io/3x-ui-auto-nginx/en/)
[![Projeyi destekleyin](https://img.shields.io/badge/Projeyi%20destekleyin-EA4AAA?style=for-the-badge)](#support-development)

[![Releases](https://img.shields.io/github/v/release/xPROMSx/3x-ui-auto-nginx)](https://github.com/xPROMSx/3x-ui-auto-nginx/releases)
[![Downloads](https://img.shields.io/github/downloads/xPROMSx/3x-ui-auto-nginx/total?label=Downloads)](https://github.com/xPROMSx/3x-ui-auto-nginx/releases)
[![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)](#technical-details)
[![Debian](https://img.shields.io/badge/Debian-13-A81D33?logo=debian&logoColor=white)](#technical-details)

[📣 Telegram kanalı](https://t.me/promsdev) · [📚 Tüm proje ve 3x-ui kılavuzları](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/)

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/">
  <picture>
    <source media="(max-width: 680px)" srcset="docs-site/assets/readme/premium-en-mobile.svg">
    <img src="docs-site/assets/readme/premium-en.svg" width="900" alt="VPS PREMIUM MANAGER hakkında daha fazla bilgi">
  </picture>
</a>

</div>

**3X-UI AUTO NGINX**, kendi VPS sunucunuzda [3x-ui](https://github.com/MHSanaei/3x-ui) ve Xray kurmak için ücretsiz bir araçtır. İki alan adı girip tek komut çalıştırmanız yeterlidir. Kurulum aracı Nginx'i, HTTPS sertifikalarını, REALITY, XHTTP ve Hysteria2 bağlantılarını, abonelik bağlantısını ve kamuflaj sitesini hazırlar. Menüden alan adlarını değiştirebilir, yedekleri yönetebilir, iki sunucuyu Kaskad olarak bağlayabilir ve kişisel DNS sunucusu kurabilirsiniz. Uyumlu kurulumlar artık sunucuyu yeniden kurmadan yerinde güncellenebilir.

> [!IMPORTANT]
> **Her bakım oturumundan önce [güncel kararlı yöneticiyi](#download-manager) indirin.** Yalnızca `bash x-ui-latest.sh` komutunu çalıştırmak kayıtlı betiği açar; yeni sürümü indirmez.
>
> - Çalışan bir sunucuyu güncellemek için Installation yerine **7 — Update** seçeneğini kullanın. Installation, onaydan sonra yönetilen verileri değiştirir.
> - 3x-ui'yi proje yöneticisi üzerinden güncelleyin. Kullanılmayan önceden yapılandırılmış gelen bağlantıları silmek veya yeniden oluşturmak yerine devre dışı bırakın; yönetilen Host kayıtlarını koruyun.
>
> [Elle değiştirebileceğiniz ayarlar](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes) · [Güncelleme kılavuzu](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/)

<a id="-why-this-project"></a>
<a id="why-this-project"></a>

## ✨ Neden bu proje?

<div align="center">

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/start/"><img src="docs-site/assets/readme/install-en.png" alt="Projeyi ilk kez kurma" width="400"></a>
<a href="#cover-sites"><img src="docs-site/assets/readme/web-en.png" alt="🌐 Kamuflaj siteleri ve HTTP/3" width="400"></a>

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/"><img src="docs-site/assets/readme/cascade-en.png" alt="Kaskad" width="400"></a>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/"><img src="docs-site/assets/readme/security-en.png" alt="VPS güvenlik kılavuzu" width="400"></a>

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/"><img src="docs-site/assets/readme/backup-en.png" alt="Yedekleme, geri yükleme ve istemciler" width="400"></a>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/"><img src="docs-site/assets/readme/dns-en.png" alt="AdGuard Home ve kişisel DNS" width="400"></a>

</div>

### Neler elde edersiniz?

- **Elle ayarlamadan kullanıma hazır sunucu.** REALITY, XHTTP ve Hysteria2 yapılandırılır. Panel adresi ve ilk istemci oluşturulursa abonelik bağlantısı verilir. Docker veya ek web sunucusu gerekmez.
- **[Yeniden kurmadan güncelleme](#installation-vs-update).** v3.0.0 ve üzeri uyumlu kurulumlar için değişikliklerden önce yedek alınır; istemciler, abonelikler, anahtarlar ve ayarlar korunur.
- **Tam kapsamlı kamuflaj siteleri.** Gezinme ve görseller içeren çok sayfalı siteler, en az 2592 tasarım ve metin seçeneği, Hysteria2 HTTP/3 kamuflajı.
- **Tek menüden yönetim.** Alan adları, yedekler, Kaskad ve hizmet adresleri; Let's Encrypt sertifikaları nginx durmadan yenilenir.
- **Kaskad, esnek rotalar ve yedek çıkış.** VPS'leri bağlayın, siteler ve istemciler için rota seçin, dengeleyici ekleyin.
- **Yedekleme ve istemci aktarımı.** Backup v3 tüm sistemi geri yükler veya istemcileri ve abonelik yollarını temiz kuruluma taşır. Panel alan adı ve gerekli abonelik türleri korunursa eski URL'ler kullanılabilir.
- **VPS güvenliği.** HTTPS, SSH erişimini koruyan UFW, genel istekleri sınırlama; isteğe bağlı Fail2ban, şifreli DNS ve otomatik güvenlik güncellemeleri.
- **Kişisel DNS ve Telegram WEB proxy.** DoH ve isteğe bağlı DoT ile AdGuard Home, menüden açılabilen ayrı Telegram proxy yöneticisi.

**Proje tamamen ücretsizdir.** Tüm özellikler zorunlu abonelik veya ücretli kısıtlama olmadan kullanılabilir.

<p align="center">
<a href="docs/SUPPORT_TR.md"><img src="docs-site/assets/readme/support-en.png" alt="Projeyi destekleyin" width="586"></a>
</p>

## 📚 Nereden başlamalı?

| Hedefiniz | Kılavuz |
| --- | --- |
| Projeyi ilk kez kurma | [Başlangıç](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/) |
| Güncelleme veya yeni sürüme geçiş | [Güncelleme kılavuzu](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/) |
| Yedekleme veya veri aktarımı | [Yedekleme, geri yükleme ve istemciler](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/) |
| Kişisel DNS ve Happ'te DoH ayarlama | [AdGuard Home ve kişisel DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh) |
| İki VPS'yi zincirleme bağlama | [Kaskad](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) |
| Kendi Telegram proxy'nizi kurma | [Telegram WEB proxy](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/) |

[Tüm İngilizce kılavuzlar](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/) · [Son sürüm](https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest)

<a id="installation"></a>
<a id="-quick-start"></a>
<a id="quick-start"></a>

## 🚀 Hızlı başlangıç

**Gerekenler:**
- Ubuntu 24.04, 26.04 veya Debian 13 yüklü temiz bir VPS.
- DNS kayıtları VPS IP'sine yönelen, panel ve REALITY için iki farklı alan adı.
- Gelen TCP/80, TCP/443 ve UDP/443 erişimi; TCP/853 yalnızca DoT için.
- root yetkili SSH erişimi. sudo yetkili normal kullanıcıyla giriş yaptıysanız VPS üzerinde `sudo -i` çalıştırın.

İlk sunucunuzsa alan adlarını hazırlama ve ilk bağlantıyı test etme adımlarını içeren kurulum kılavuzunu izleyin. [Başlangıç](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/).

> [!CAUTION]
> Çalışan bir VPS'de **1 - Installation** yalnızca bilinçli yeniden kurulum içindir; onaydan sonra eski yönetilen veriler silinir. v3.0.0 ve üzeri uyumlu kurulumlarda Update kullanın; diğer durumlarda Backup arşivini VPS dışında saklayıp temiz kurulum ve istemci aktarımı kılavuzunu izleyin. [Temiz kurulum ve istemci kurtarma](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall).
>
> Mevcut bir kurulum algılanırsa betik, yönetilen verilerin silineceğini bildirir ve tam olarak **YES** yazmanızı ister. Yeniden kurulum 3X-UI veritabanını ve nginx yapılandırmasını değiştirir. Ayrıca:
> - önceki kurulumda XTLS Vision varsa ve bu kez seçmezseniz (veya farklı bir alan adı seçerseniz), yükleyicinin oluşturduğu eski Vision sertifikası silinir. YES sorulmadan önce bunun uyarısı gösterilir;
> - önceki kurulumda AmneziaWG varsa ve tekrar seçilmezse 8443/udp portu kapanır (bunun için ayrı uyarı yoktur).
>
> **Backup kopyanızı önceden VPS dışında saklayın.**

VPS üzerinde root olarak çalıştırın (sudo yetkili bir kullanıcıyla giriş yaptıysanız önce `sudo -i` çalıştırın):

<a id="download-manager"></a>

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

**1 — English** seçin. Ana menü açılır. Temiz bir VPS'de **1 — Installation** seçeneğini kullanın. Kurulum bitince panel giriş bilgilerini ve abonelik URL'sini güvenli bir yerde saklayın, aboneliği istemci uygulamasına ekleyip bağlantıyı test edin.

### Sunucu için tek yönetici

<p align="center">
  <img src="docs-site/assets/readme/menu-en.png" alt="3X-UI AUTO NGINX İngilizce ana menüsü" width="512">
</p>

Menüden kurulum, güncelleme, alan adı değiştirme, yedekleme, Kaskad ve Telegram proxy işlemlerini yapabilirsiniz. **6 - My server details** hizmet adreslerini ve kullanıcı adlarını gösterir, parolaları göstermez. **7 - Update** v3.0.0 ve üzeri uyumlu kurulumlar içindir. Parametresiz çalıştırmak yöneticiyi açar; etkileşimli SSH terminali gerekir.

<details>
<summary><strong>Alternatif indirme — GitHub Releases kullanılamıyorsa</strong></summary>

**`main` dalında projenin alfa sürümü bulunur.** Bu sürümün kurulması önerilmez. Yukarıdaki ana komutla kararlı sürümü kullanın.

```bash
curl -fSL https://raw.githubusercontent.com/xPROMSx/3x-ui-auto-nginx/main/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

</details>

<a id="installation-options"></a>

### Kurulum seçenekleri

Kurulumda yedi ana soru vardır; bazılarının ek soruları bulunur. Varsayılan yanıtlar çoğu kullanıcı için uygundur.

| No | Soru | Öneri |
| --- | --- | --- |
| 1 | Panel alan adı | İlk alan adınız |
| 2 | REALITY alan adı | İkinci alan adınız |
| 3 | Gelişmiş VPS güvenliği | `Y` |
| 4 | Ek bağlantılar (ayrı ayrı seçilir) | `N` gerekmiyorsa |
| 5 | Rus siteleri için WARP | `N` normal uluslararası kurulum ve Kaskad giriş VPS'si için |
| 6 | AdGuard Home | `N` kişisel DNS gerekmiyorsa |
| 7 | İstemci ve abonelik | `Y` ilk kurulumda, istemci aktarımında `N` |

[Başlangıç](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/)

<details>
<summary><strong>Alan adları, başlatma parametreleri ve ek seçenekler</strong></summary>

<a id="1--3x-ui-panel-domain"></a>

### 1. 🌐 3X-UI panel alan adı

Yönetim paneline, aboneliklere ve ek web hizmetlerine erişmek için kullanacağınız alan adını girin.

<a id="2--vless-reality-domain"></a>
<a id="2-️-vless-reality-domain"></a>

### 2. 🛰️ VLESS REALITY alan adı

REALITY için ikinci bir alan adı girin. Her iki alan adının DNS kayıtları da VPS'inizin IP adresine işaret etmelidir.

**Uyarı:** kurulum parametreleriyle çalıştırmak dil seçimini ve ana menüyü atlayarak Installation işlemini doğrudan başlatır. Yalnızca temiz bir VPS'de veya Backup arşivini VPS dışında sakladıktan sonra bilinçli bir yeniden kurulum için kullanın. İki alan adını komut satırında belirtebilirsiniz:

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh -subdomain panel.example.com -reality_domain reality.example.com
```

`panel.example.com` ve `reality.example.com` değerlerini kendi alan adlarınızla değiştirin. İsteğe bağlı özellikler kurulum sırasında yine sorulur.

<a id="3--enhanced-vps-security"></a>

### 3. 🔐 Gelişmiş VPS güvenliği

Kurulum aracı SSH koruması için Fail2ban'ı, şifreli sistem DNS'ini (DoT) ve otomatik güvenlik güncellemelerini yapılandırır. Koşullar uygunsa, ek güvenlik seçiminizden bağımsız olarak 1 GiB swap dosyası da oluşturur.

- **Otomatik güvenlik güncellemeleri.** Paket listeleri 02:30'da güncellenir, güvenlik güncellemeleri 02:50'de yüklenir.
- **Otomatik yeniden başlatma — 04:38.** Güncellemeler yeniden başlatma gerektiriyorsa sunucu bu saatte, **aktif kullanıcı oturumları olsa bile** yeniden başlatılır; mevcut bağlantılar kesilebilir.

Saatler VPS'in yerel saat dilimine göredir.

**Önemli:** Bu seçenek SSH parola girişini kapatmaz ve sunucu yönetiminin yerini almaz. Önce SSH anahtarıyla girişi ayarlayın, ardından parola ile kimlik doğrulamayı kendiniz kapatın.

[VPS güvenlik ayarları](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

### 4. 🧩 Ek bağlantılar

REALITY, XHTTP ve Hysteria2 otomatik kurulur. İsterseniz VLESS WebSocket, Trojan gRPC, XTLS Vision, AmneziaWG ve CDN için XHTTP bağlantılarını ayrıca seçebilirsiniz.

`N` seçilirse ek bağlantılar oluşturulmaz ve 4.1-4.4 soruları atlanır. `y` yanıtıyla her biri ayrı ayrı sorulur.

#### 4.1. WebSocket ve Trojan gRPC

`y` seçilirse iki bağlantı da etkin olarak oluşturulur. `N` seçilirse hiçbiri oluşturulmaz.

<a id="4--vless-xtls-vision"></a>

#### 4.2. 🔗 VLESS XTLS Vision

**XTLS Vision üçüncü ve ayrı bir alan adı gerektirir**; bu alan adı panel ve REALITY alan adlarından farklı olmalıdır. DNS kaydı VPS IP adresine yönlendirilmelidir. HTTPS sertifikası ve nginx yönlendirmesi otomatik yapılandırılır.

<a id="5--amnezia-wg"></a>

#### 4.3. 🔑 Amnezia WG

Kurulum aracı **UDP/8443** üzerinden AmneziaWG 3.1'i yapılandırır ve gerekli UFW kuralını otomatik ekler.

Kurulumdan sonra 3X-UI panelinden bir istemci oluşturun ve uyumlu bir Amnezia uygulaması için yapılandırmayı veya `vpn://` bağlantısını alın.

Kurulum aracı sunucu bağlantısını oluşturur; AmneziaWG istemcilerini otomatik oluşturmaz.

<a id="xhttp-cdn"></a>

#### 4.4. 🌐 CDN için VLESS + XHTTP

> `Add an additional CDN-compatible XHTTP connection? [y/N]:`

İstemci ile Xray arasında ek VLESS ML-KEM-768 native şifrelemesi varsayılan olarak etkindir ve Vision destekler. İstemci çekirdeği VLESS Encryption desteklemelidir; şifreleme panelden kapatılabilir.

*Ek bağlantı · Varsayılan olarak kurulmaz (`N`)*

CDN üzerinden kullanıma önceden hazırlanmış, packet-up modunda XHTTP taşımasını kullanan ayrı bir VLESS bağlantısı oluşturulur. Bağlantı 3X-UI panelinde devre dışı bırakılmış olarak oluşturulur.

Panelin mevcut HTTPS alan adı kullanılır; ek alan adı veya sertifika gerekmez. Etkinleştirdikten sonra bağlantı CDN olmadan doğrudan da kullanılabilir.

CDN kullanmak için sağlayıcınızı kendiniz yapılandırmalı ve 3X-UI içindeki Host ayarlarını değiştirmelisiniz. Kurulum aracı CDN hizmetlerini yapılandırmaz; kendi ihtiyaçlarınıza uyarlayabileceğiniz hazır bir sunucu profili sağlar.

<a id="warp-ru"></a>

### 5. 🌐 Rus siteleri için Cloudflare WARP

*İsteğe bağlı yönlendirme · Rusça menüde varsayılan olarak açık (`Y`), İngilizce menüde kapalı (`N`)*

Bu VPS'i Kaskad giriş sunucusu olarak kullanacaksanız `N` seçin. WARP giriş sunucusuyla uyumlu değildir, ancak çıkış sunucusunda kullanılabilir.

Özellik etkinleştirildiğinde kurulum aracı Cloudflare'a bir cihaz kaydeder ve hizmet koşullarını kabul eder.

Kurulum aracı, Xray yapılandırmasına `warp-masque` adlı bir giden bağlantı ve üç yönlendirme kuralı ekler:

- **WARP - RU:** `geosite:category-ru` listesindeki Rus alan adları.
- **WARP - RU2:** `geoip:ru` listesindeki IP adresleri.
- **WARP - RU3:** `ipify.org`, `ifconfig.me`, `checkip.amazonaws.com`, `ipapi.is`, `iplocate.io`, `ip.sb` ve `2gis.com`.

Kurallar yönlendirme listesinin sonuna eklenir; önceki kurallar önceliğini korur. Bu, istemciler için ayrı bir bağlantı profili veya sistem genelinde çalışan bir VPN değildir: yönlendirme Xray içinde yapılır.

[Bağlantılar, nginx ve WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<a id="7--adguard-home--dns-over-https"></a>
<a id="6--adguard-home--dns-over-https"></a>

### 6. 🛡️ AdGuard Home + DNS-over-HTTPS ve DNS-over-TLS

Reklam ve izleyicileri engellemek, istemcileri yönetmek ve DNS sorgularını şifrelemek için kişisel DNS sunucusu. Cihazlar DoH veya isteğe bağlı DoT kullanabilir; örneğin Android'in «Özel DNS» ayarıyla.

Ek alan adı gerekmez.

Adresler kurulum raporunda ve daha sonra **6 - My server details** bölümünde gösterilir. AdGuard Home parolası sonradan görüntülenemez; kurulumda kaydedin.

AdGuard Home, VPS'nin sistem DNS'inden bağımsızdır. Kurulumu VPS'nin, Xray'in veya istemci uygulamalarının DNS'ini otomatik olarak buraya yönlendirmez. Kullanmak istediğiniz cihaz veya uygulamada DNS'i ayarlayın, ardından AdGuard Home sorgu günlüğünü kontrol edin.

İzin verilen istemciler listesi yapılandırılmadıysa rastgele DoH yolu kişisel kullanım için yeterlidir. URL'yi gizli tutun: rastgele bir yolu tahmin etmek zordur, ancak bu bir kimlik doğrulama yöntemi değildir.

[ClientID](https://adguard-dns.io/kb/adguard-home/clients/#clientid) isteğe bağlıdır. Özellikle tahmin edilebilir `/dns-query` yolunu kullanan eski kurulumlarda cihazları ayırt etmek, ayrı kurallar belirlemek ve erişimi kısıtlamak için yararlıdır. Uzun rastgele kimliklerle kalıcı istemciler oluşturun; erişimi kısıtlamak istiyorsanız bunları **Settings → DNS settings → Access settings → Allowed clients** bölümüne ekleyin. Gerekli diğer kayıtları koruyun.

[AdGuard Home ve kişisel DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/)

#### 6.1. DNS-over-TLS (DoT)

DoT özellikle Android'in yalnızca alan adı alan «Özel DNS» ayarında kullanılır. İhtiyacınız yoksa `N` olarak bırakın.

- DoT, `panel.example.com` adresinde **853** portunu kullanır. UFW kuralı otomatik eklenir, panel alan adının sertifikası kullanılır.
- **853 portu tüm internete açıktır.** DoT ClientID taşımaz; sunucu adresini bilen herkes bağlanabilir. Aşırı yükü önlemek için kaynak IP başına eşzamanlı bağlantı sayısı yaklaşık 50 ile sınırlıdır.
- DoT sorguları AdGuard Home günlüğünde `127.0.0.1` olarak görünür, çünkü Nginx bunları aynı sunucuda yerel olarak iletir. Günlükten farklı DoT cihazları ayırt edilemez.
- İzin verilen istemciler listesi yapılandırılmışsa DoT'nin çalışması için `127.0.0.1` adresini ekleyin; yukarıdaki ClientID açıklamasına bakın.

[DoT'yi ayarlama veya kapatma](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#device-dot)

<a id="7--otomatik-istemci-ve-abonelik-oluşturma"></a>

<a id="8--otomatik-istemci-ve-abonelik-oluşturma"></a>

<a id="7--automatic-client-and-subscription"></a>
<a id="8--automatic-client-and-subscription"></a>

### 7. 👤 Otomatik istemci ve abonelik oluşturma

İlk istemci için Y, Backup arşivinden istemcileri geri yükleyecekseniz N seçin. Abonelik bağlantısını uyumlu uygulamaya ekleyin.

</details>

Kurulum sonunda **panel adresi, kullanıcı adı ve parola, tanılama adresi ve abonelik bağlantısı** (otomatik istemci oluşturulduysa) gösterilir. AdGuard Home seçildiyse yönetim adresi, parolası ve DoH uç noktası da görüntülenir. WARP yapılandırmasının sonucu da raporda gösterilir.

> [!IMPORTANT]
> Installation `PARTIAL` sonucu veya uyarı verirse son raporda **Core stack** (ana sistem) ve **Project Update** (Update kullanılabilirliği) satırlarını kontrol edin. İsteğe bağlı bir özelliğin (örneğin sistem DoT) güvenli geri alınması ana sistemi ve Update'i çalışır durumda bırakabilir. Sorunu teşhis etmeden yeniden kurmayın; ana sistemin çalışması veya geri alma doğrulanmadıysa bildirilen hatayı inceleyin.

İşletim sistemi güncellemesi yeniden başlatma gerektiriyorsa kurulum aracı bunu bildirir. **İlk yeniden başlatma elle yapılır:** `sudo reboot`.

<a id="installation-vs-update"></a>

## 🔄 Güncelleme veya yeni sürüme geçiş

<a id="projeyi-güncelleme"></a>
<a id="update-in-place"></a>
<a id="updating-the-project"></a>

### Yeniden kurmadan güncelleme

**v3.0.0 ve üzeri uyumlu kurulumlar:** VPS'de bir kopya bulunsa bile güncel kararlı yöneticiyi indirin. Yönetici uyumluluğu kontrol eder, değişikliklerden önce Backup v3 oluşturup doğrular, yönetilen yapılandırmayı ve gerektiğinde eski bileşenleri günceller. İstemciler, abonelikler, anahtarlar, panel ayarları, Kaskad ve yönlendirme kuralları korunur.

> [!CAUTION]
> **Kurulumun Update ile uyumluluğunu koruyun.** Kullanmadığınız önceden yapılandırılmış gelen bağlantıları silmek veya yeniden oluşturmak yerine devre dışı bırakın; bunların yönetilen Host kayıtlarını silmeyin. Kendi gelen bağlantılarınızı ekleyebilirsiniz. 3x-ui'yi proje üzerinden güncelleyin; Update, indirilen yönetici için doğrulanmış sürümden daha yeni bir paneli reddeder. Güncel kararlı yönetici kurulu paneli zaten destekliyorsa panel korunur; sürüm düşürmek gerekmez. Xray'i elle güncellemek desteklenir: Update aynı veya daha yeni çekirdeği korur, eski çekirdeği günceller. Doğrulanmış panelle gelen çekirdeği tercih edin; farklı bir sürüm panel işlevlerini veya bağlantıları bozabilir. Elle değişiklik yapmadan önce yedek alın. [Ayrıntılar](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes).

**[Adım adım yerinde Update](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#why-no-update)**

Çalışan VPS'de root olarak (gerekiyorsa önce `sudo -i`) şu komutu çalıştırın:

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

**1 — English → 7 — Update** seçin, uyarıyı okuyun ve `y` ile onaylayın.

`SUCCESS` güncellemenin tamamlandığını, `UP TO DATE` ise güncelleme gerekmediğini gösterir. Paneli ve bir istemci bağlantısını kontrol edin; yeni yedek oluşturulduysa VPS dışında saklayın. Bağlantılar kısa süreli kesilebilir, yönetilen kamuflaj siteleri yeniden oluşturulabilir ve yönetilen Nginx veya taşıma ayarlarında yaptığınız elle değişiklikler değiştirilebilir. Gerekirse istemci profillerini yenileyin.

Update uyumlu bir kurulum (`update_contract=1`) gerektirir ve kurulumda seçmediğiniz seçenekleri eklemez. Güncelleme başarısız olursa hatayı ve geri alma sonucunu kontrol edin. `ROLLBACK UNVERIFIED` görürseniz durun, yedek ve kurtarma dosyalarını koruyun; yeniden kurulum yapmayın.

[Güncelleme hata kurtarma kılavuzu](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#update-error)

<a id="update-from-2x"></a>

### 2.x sürümünden geçiş

**2.x sürümünden veya Update uyumluluğu doğrulanmamış bir kurulumdan geçiş ya da bilinçli olarak temiz yapılandırma oluşturma:**

1. Backup v3 oluşturup VPS dışına indirin. Özel giden bağlantıları, yönlendirme kurallarını ve diğer ayarları ayrıca saklayın.
2. Yeni sürümü mevcut veya yeni VPS'ye kurun. Abonelik URL'lerini korumak için eski panel alan adını kullanın ve otomatik istemci oluşturmayı atlayın.
3. **3 — Backups → 4 — Restore clients and subscriptions** seçeneğini seçip arşivinizi belirtin.
4. Özel ayarları yeniden uygulayın, abonelikleri yenileyin ve bağlantıları test edin.

Tam Restore, projeyi güncellemek için değil arşivlenmiş yapılandırmaya dönmek içindir.

**[Temiz kurulum ve istemci kurtarma](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall)**

[Tam geri yükleme](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore)

Projenin doğrulanmış bileşen sürümleri için Update kullanın. Daha yeni bir panel Update'i engelleyebilir, ancak aynı veya daha yeni Xray çekirdeği korunur. nginx, Linux çekirdeği ve diğer sistem paketlerini işletim sistemi araçlarıyla ayrı güncelleyin.

<a id="cover-sites"></a>

## 🌐 Kamuflaj siteleri ve HTTP/3

**Basit yer tutucu sayfalar yerine gerçek web siteleri.** Yeni kurulumlarda panel ve REALITY için otomatik olarak farklı, çok sayfalı siteler oluşturulur. Çalışan gezinme bağlantıları, görseller ve mobil uyumlu tasarımlarla birlikte en az 2592 hazır tasarım ve metin kombinasyonu bulunur. İsteğe bağlı XTLS Vision için ayrı bir site seçilir.

**Her kurulumun görünümü farklıdır.** Site adları, renkler, görseller, simgeler ve metinler otomatik olarak kişiselleştirilir. Ek sayfalarda farklı içerikler ve yayın tarihleri bulunur. Seçilen tasarım Backup/Restore ve alan adı değişiklikleri sırasında korunur. Update sırasında yönetilen kamuflaj siteleri yeniden oluşturulabilir.

**HTTP/3 kamuflajlı Hysteria2.** REALITY alan adında TCP üzerinden normal HTTPS ve UDP üzerinden kimlik doğrulaması yapılmamış HTTP/3 istekleri aynı eksiksiz web sitesini görüntüler. Panel ve abonelikler, halka açık HTTP/3 kamuflajından ayrı tutulur.

**Aşırı HTTP isteklerine karşı koruma.** v2.9.0'dan itibaren yeni kurulumlarda Nginx, herkese açık kamuflaj sitelerinde her IP ve site için saniyede 20, site başına toplam saniyede 200 istek sınırı uygular ve kısa süreli artışlara izin verir. Sınırı aşan isteklere siteyle uyumlu bir hata sayfası ve HTTP 429 yanıtı verilir. Bu sınırlar proxy bağlantılarını, paneli, abonelikleri, AdGuard Home'u veya Telegram WEB Proxy'yi etkilemez. DDoS korumasının yerini tutmaz.

<a id="-connection-profiles"></a>

<a id="connection-profiles"></a>

## 🚀 Bağlantı profilleri

| Bağlantı | Ne zaman oluşturulur |
| --- | :---: |
| VLESS + REALITY | ✅ Her zaman, etkin |
| VLESS + XHTTP | ✅ Her zaman, etkin |
| Hysteria2 | ✅ Her zaman, etkin |
| VLESS + WebSocket (TLS) | 🔧 İsteğe bağlı, seçilirse etkin |
| Trojan + gRPC | 🔧 İsteğe bağlı, seçilirse etkin |
| VLESS + XTLS Vision | 🔧 İsteğe bağlı, üçüncü alan adı gerekir |
| Amnezia WG | 🔧 İsteğe bağlı |
| VLESS + XHTTP for CDN | 🔧 İsteğe bağlı, kapalı oluşturulur |

REALITY, XHTTP ve Hysteria2 kurulumdan hemen sonra çalışır. Diğer bağlantılar yalnızca 4. adımdaki ek bağlantı sorusuna `y` yanıtı verilirse oluşturulur. Seçilmeyen bağlantılar oluşturulmaz.

CDN için XHTTP kapalı oluşturulur; etkinleştirilip istemci bağlanana kadar aboneliklerde yer almaz. 2.7.0 öncesinde kurulmuş sunuculardaki WebSocket ve Trojan gRPC ise eskisi gibi mevcut ve devre dışı kalır.

İstemcileri kurulum sırasında veya daha sonra panelde oluşturabilirsiniz. AmneziaWG için ayrı istemci gerekir. Uyumluluk kullanılan istemci uygulamasına ve sürümüne, CDN XHTTP için ayrıca CDN sağlayıcısına bağlıdır.

[Bağlantılar, nginx ve WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<a id="subscriptions"></a>

### Abonelikler

Standart abonelikler, JSON ve **Mihomo / Clash** nginx üzerinden HTTPS ile sunulur. `provider=1`, tam Clash yapılandırması yerine proxy provider'lar için özgün aboneliği döndürür.

<a id="nodes"></a>

## 🌐 3x-ui düğümleriyle birden çok VPS'yi yönetme

Düğüm, ana panel üzerinden yönetilen başka bir 3x-ui panelidir. Birden çok sunucunun istemcilerini ve gelen bağlantılarını yönetebilir, bağlantı profillerini tek abonelikte birleştirebilirsiniz. Örneğin Kaskad giriş sunucusunu mevcut çıkış paneline ekleyin; seçtiğiniz istemcilere yalnızca giriş bağlantılarını veya iki VPS'deki XHTTP bağlantılarını sunun. Abonelik URL'leri değişmez.

**Eski bağlantıları kaldırmadan önce:** ana paneldeki abonelik yenileme aralığını ve istemci uygulamasında otomatik yenilemenin açık olup olmadığını kontrol edin. Önce yeni bağlantıları ekleyin, indirildiklerini ve çalıştıklarını doğrulayın, sonra eski bağlantıların ilişkilendirmesini kaldırın. Düğüm yönetimi ve Kaskad yönlendirmesi farklı işlevlerdir. Her paneli Nodes sayfasından değil, proje yöneticisi üzerinden güncelleyin.

[Adım adım kılavuz](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/nodes/) · [3x-ui düğüm belgeleri (İngilizce)](https://github.com/MHSanaei/3x-ui/blob/v3.12.0/docs/content/docs/en/operations/multi-node.mdx).

<a id="change-domains"></a>

## 🌐 Alan adlarını değiştirme

Ana menüden **2 — Change Domains** seçin. Panel alan adını, REALITY alan adını veya ikisini yeniden kurulum olmadan değiştirebilirsiniz. Yeni DNS kayıtları VPS'yi göstermeli ve sertifika alımı için TCP/80 erişilebilir olmalıdır. Alan adları birbirinden ve Vision alan adından farklı olmalıdır.

Değişikliklerden önce otomatik olarak tam Backup v3 oluşturulur. İstemciler, anahtarlar, ayarlar ve trafik istatistikleri korunur. Vision alan adı değişmez. İşlemden sonra abonelik URL'lerini ve istemci yapılandırmalarını güncellemeniz gerekebilir.

Yalnızca tanınan proje kurulumları desteklenir; buna uyumlu v2.1.7 kurulumları da dahildir. Hata olursa **yedekleri veya kurtarma verilerini silmeyin**. `ROLLBACK_UNVERIFIED` görürseniz işlemi durdurun ve tanılama bilgilerini saklayın. [Ayrıntılar, sınırlamalar ve kurtarma](docs/MANAGER.md#change-domains).

[Adım adım alan adı değiştirme](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/)

<a id="backup--restore"></a>

<a id="backup-restore"></a>

## 💾 Yedekleme ve geri yükleme

Ana menüde **3 — Backups** bölümünü açarak yedek oluşturabilir, arşivleri listeleyebilir veya Restore çalıştırabilirsiniz. İşletim sistemini yeniden kurduktan sonra ya da başka bir VPS'ye taşınırken yedeği kullanabilirsiniz. Geri yükleme için işletim sistemi, sürümü ve işlemci mimarisi yedekle aynı olmalıdır.

Tam Backup v3 arşivlenmiş yönetilen sistemi geri yükler; **Restore clients and subscriptions** ise yalnızca kullanıcı verilerini yeni kuruluma aktarır. Uyumlu kurulumlar için [Update](#installation-vs-update) kullanın. Güncel yönetici Backup v3'ü (projenin v2.4.0 sürümünden itibaren oluşturulur) destekler; eski arşiv biçimleri desteklenmez. Yedek biçiminin sürümü ile projenin sürümü farklıdır. TWPM verileri ayrı yönetilir ve hedef VPS'de TWPM kuruluysa tam Restore engellenir.

Yeni bir VPS'te menüden Restore yapıldığında otomatik sistem güncellemelerinin bitmesi beklenir (en fazla 60 dakika); bu sırada sunucuyu yeniden başlatmayın.

Backup v3 arşivleri `/var/backups/x-ui/` konumunda saklanır. VPS dışında bir kopyasını tutun; arşivler parolalar, özel anahtarlar ve istemci verileri içerir.

| Hedefiniz | Kılavuz |
| --- | --- |
| Yedek oluşturma ve indirme | [Yedek oluşturma](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#create-backup) |
| Önceki duruma dönme veya tüm sistemi taşıma | [Tam geri yükleme](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore) |
| Temiz kurulumda istemcileri ve abonelik yollarını koruma | [İstemci aktarımı](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients) |

<a id="recovery-on-a-new-vps"></a>

<a id="restore-on-new-vps"></a>

### Yeni bir VPS'e geri yükleme

Yedek arşiviyle aynı işletim sistemi ailesine, sürümüne ve mimarisine sahip temiz bir VPS kullanın. Backup v3 arşivini VPS'de özel bir dizine, örneğin `/var/backups/x-ui/` konumuna kopyalayın. IP değiştiyse alan adlarını yeni IP'ye yönlendirin.

1. SSH üzerinden root olarak bağlanın, [Hızlı başlangıç](#installation) komutuyla kararlı yöneticiyi indirip çalıştırın.
2. Installation yerine **3 — Backups → 3 — Restore backup** seçeneğini seçin. Arşivi seçip onaylayın.
3. Security ve UFW sorularını yanıtlayın. Paneli, abonelikleri, proxy bağlantılarını ve ek hizmetleri kontrol edin.

Projeyi önceden kurmayın. Tam Restore arşivlenmiş yapılandırmayı geri getirir. SSH erişimi, işletim sistemi ayarları ve diğer hizmetler yöneticinin sorumluluğundadır. Hedef VPS'de TWPM kuruluysa tam Restore engellenir; TWPM verilerini ayrı saklayıp yönetin.

<details>
<summary><strong>Deneyimli kullanıcılar için komutlar ve acil dosya çıkarma</strong></summary>

Komut satırından root olarak şunları çalıştırabilirsiniz:

```bash
x-ui-backup backup
x-ui-backup list
```

**Geri yüklemeden önce:** Restore komutu yönetilen verileri değiştirir. Menüden farklı olarak UFW'yi etkinleştirmez veya ek Security ayarlarını yapılandırmaz. `ARCHIVE.tar.gz` yerine güvenilir yedeğinizin dosya adını yazın.

```bash
x-ui-backup restore /var/backups/x-ui/ARCHIVE_NAME.tar.gz
```

Restore kullanılamıyorsa paket kurmadan veya hizmet başlatmadan elle kurtarma için dosyaları çıkarın. Bash, Python 3 ve arşiv ile hedefe erişim gerekir; root gerekli değildir:

```bash
x-ui-backup extract /path/to/archive.tar.gz ./recovered-backup
```

Hedef dizin yeni olmalıdır; özgün yollar `files/` altında korunur ve bağlantılar atlanır. Veriler gizli bilgiler içerir; çalışan sunucuya herhangi bir dosyayı kopyalamadan önce inceleyin.

</details>

<a id="restore-clients"></a>

### İstemcileri ve abonelikleri geri yükleme

Yeni veya yeniden kurulmuş VPS'de kurulumu bitirdikten sonra **3 — Backups → 4 — Restore clients and subscriptions** seçeneğini açın. Normal bir Backup v3 arşivini numarasıyla seçin veya mutlak yolunu girin. Yeni panelin giriş bilgilerini ve etkinse 2FA kodunu girin. Kullanıcı verileri tüm sistem değiştirilmeden çalışan kuruluma aktarılır.

Arşivden istemci kimlikleri, bağlantı bilgileri, durum, limitler, son kullanma tarihleri, desteklenen sayaçlar ve ortak RAW ve JSON yolları alınır. İstemcilere uygun tüm etkin yerel bağlantılar atanır. Alan adı, sertifikalar, bağlantı ayarları ve altyapının geri kalanı mevcut kurulumdan gelir. Panel AmneziaWG adreslerini mevcut alt ağdan atar. Özel gelen bağlantılar, istemcilerin özel bağlantı atamaları, giden bağlantılar, yönlendirme kuralları, yük dengeleyiciler ve diğer sunucu ayarları aktarılmaz; gerekenleri yeniden oluşturun.

Başarılı aktarımdan sonra panel alan adı ve gereken abonelik türleri korunursa eski abonelik URL'leri geçerli kalır. IP değiştiyse DNS üzerinden alan adını yeni VPS'ye yönlendirin. Yeni kurulumun farklı yollarla oluşturduğu önceki URL'ler çalışmayı bırakabilir. Yeni bağlantı ayarlarını yüklemek için uygulamalarda abonelikleri yenileyin; tekil bağlantı adresleri değişebilir.

E-posta veya abonelik kimliği çakışırsa mevcut kayıt korunur ve arşivdeki istemci atlanır. Boş kimlikler ve arşivde birden fazla kayıtta kullanılan kimlikler de atlanır. `PARTIAL` yolların uygulandığını ve bazı istemcilerin atlandığını, kayıtların eksik olduğunu veya doğrulamanın tamamlanamadığını gösterir. İstemcileri, limitleri, son kullanma tarihlerini ve bağlantıları 3x-ui panelinden kontrol edin.

[İstemci aktarımı](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients) · [2.x sürümünden geçiş](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall)

<a id="cascade"></a>

## 🔗 İki sunuculu Kaskad

<p align="center">
<img src="docs-site/assets/readme/cascade-routing-en.png" width="900" alt="Varsayılan yönlendirme: düz turuncu rota çıkış VPS'si üzerinden, kesikli mavi rota Rus kaynaklarına doğrudan.">
<br><sub>Varsayılan yönlendirme: düz turuncu rota çıkış VPS'si üzerinden, kesikli mavi rota Rus kaynaklarına doğrudan.</sub>
</p>

Kaskad, 3X-UI AUTO NGINX kurulu iki VPS'i birbirine bağlar: cihazlar giriş sunucusuna bağlanır ve internete çıkış sunucusu üzerinden erişir. Bir VPS'e bağlanmakta sorun yaşıyorsanız veya başka bir ülkedeki sunucu üzerinden internete çıkmanız gerekiyorsa yararlı olabilir.

Rus siteleri ve Rus IP adreslerine giriş sunucusundan doğrudan erişilir. Kurulumdan sonra giriş VPS'inin yönlendirme kurallarından bu davranışı kapatabilirsiniz. Önceki yönlendirme kurallarının eşleşmediği diğer trafik çıkış sunucusundan geçer.

Kurulum için ana menüden **5 — Cascade** seçin. Yapılandırma dosyalarını elle düzenlemeniz gerekmez.

- **WARP:** giriş sunucusuyla uyumlu değildir. Yapılandırılmışsa bağlamadan önce 3X-UI panelinden giden bağlantısını ve kurallarını kaldırın. Çıkış sunucusunda kullanılabilir.
- **AmneziaWG:** bu bağlantılar çıkış sunucusundan geçmez.
- **Yönlendirme kuralları:** daha önce tanımlanan kurallar trafiğin bir kısmını başka yollara yönlendirebilir. Yönetici bağlanmadan önce uyarır.
- **Çıkışa ulaşılamazsa:** yedek çıkışa sahip bir yük dengeleyici yapılandırmadığınız sürece bu çıkışa yönlendirilen trafik bağlantı geri gelene kadar çalışmaz.
- **Vision üzerinden QUIC:** UDP/443 bu Kaskad üzerinden geçmez.
- **Alan adı değişikliği:** çıkış VPS'inin alan adlarını değiştirirseniz giriş sunucusundan yeniden bağlamanız gerekir.

| Hedefiniz | Kılavuz |
| --- | --- |
| İki VPS'yi bağlama | [Kaskad](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) |
| REALITY veya XHTTP ile başka sunucu ekleme | [REALITY veya XHTTP ile başka sunucu ekleme](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/import-reality/) |
| Siteler, istemciler ve gelen bağlantılar için rota seçme | [Siteler, istemciler ve gelen bağlantılar için rota seçme](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/routing/) |
| Arıza durumunda yedek çıkışa geçme | [Arıza durumunda yedek çıkışa geçme](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/) |

<details>
<summary><strong>Kaskad kurulumu, durum kontrolü ve bağlantıyı kesme</strong></summary>

### Gerekenler

Değişikliklerden önce her VPS'nin Backup arşivini sunucu dışında saklayın. Her iki sunucuda root olarak [güncel kararlı yöneticiyi](#download-manager) indirin.

- 3X-UI AUTO NGINX çalışan iki VPS.
- Her sunucunun 3X-UI panel kullanıcı adı ve parolası.
- Menüde **5 — Cascade** bulunan güncel kurulum betiği.
- Giriş sunucusunda WARP kurulu olmamalıdır (elle kaldırabilirsiniz).

### 1. Çıkış sunucusunda anahtar oluşturma

İnternete çıkış için kullanacağınız VPS'te güncel kurulum betiğini çalıştırın.

**5 — Cascade → 1 — Create key (exit server)** seçin.

3X-UI panel kullanıcı adı ve parolasını girin. Giriş sırasında karakterler gizlenir ve bilgiler kaydedilmez. Yönetici, mevcut REALITY bağlantısında `cascade` adlı bir istemci oluşturur ve `vless://` ile başlayan bir anahtar bağlantısı gösterir.

Bağlantıyı kopyalayın. İkinci sunucuda kullanacaksınız.

**Anahtar bağlantısını paylaşmayın:** bu bağlantıya sahip olanlar istemciyi kullanarak bağlanabilir.

### 2. Giriş sunucusunu bağlama

Cihazlarınızın bağlandığı VPS'te güncel kurulum betiğini çalıştırın.

**5 — Cascade → 2 — Connect exit server (entry server)** seçin.

3X-UI panel kullanıcı adı ve parolasını girin (kaydedilmezler), ardından ilk adımdaki anahtar bağlantısını yapıştırın. Yapıştırdığınız bağlantı terminalde görünür ancak kaydedilmez.

Yönetici önce çıkış sunucusuyla bağlantıyı test eder. Başarılı olursa `cascade-exit` adlı giden bağlantıyı ve üç `CASCADE` yönlendirme kuralını ekler.

Rus siteleri ve IP adresleri, ilgili kuralları daha sonra kapatmadığınız sürece giriş sunucusundan doğrudan açılır. Diğer uygun trafik çıkış sunucusundan geçer.

**Ayarlar uygulanırken tüm kullanıcıların bağlantısı birkaç saniyeliğine kesilebilir.** Denetim başarısız olursa yönetici önceki yapılandırmayı geri yüklemeyi dener ve sonucu bildirir.

Mevcut istemci bağlantıları ve abonelikler kullanılmaya devam eder. Kaskad için ayrı istemci profili oluşturmanız gerekmez.

### 3. Durumu kontrol etme

Her VPS'te **5 — Cascade → 3 — Status** bölümünü açın.

Yönetici diğer işlemlerde olduğu gibi panel kullanıcı adını ve parolasını sorar.

Sunucudaki giriş ve çıkış rollerinin yapılandırılıp yapılandırılmadığını ve Xray'in çalışıp çalışmadığını gösterir. Bu işlem ayarları değiştirmez.

Ardından giriş VPS'sine bağlı bir cihazdan genel IP adresini kontrol edin.

### 4. Kaskad bağlantısını kesme

Önce giriş VPS'sinde **5 — Cascade → 4 — Disable** ile giriş rolünü devre dışı bırakın. Çıkış istemcisini ancak başka bir giriş sunucusu kullanmıyorsa silin. Bir dengeleyici `cascade-exit` bağlantısına bağımlıysa önce [dengeleyici kılavuzuna](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/) göre bu bağımlılığı kaldırın.

**Giriş sunucusunda** yönetici `cascade-exit` bağlantısını ve üç `CASCADE` kuralını kaldırmayı önerir. Diğer bağlantılar ve panel kuralları korunur.

**Çıkış sunucusunda** yalnızca `cascade` istemcisi silinir. Bu anahtarı kullanan giriş sunucuları artık ilgili çıkış üzerinden trafik gönderemez.

Her rolün kaldırılması ayrı onay gerektirir. Giriş sunucusundaki değişiklikler kullanıcı bağlantılarını kısa süreliğine kesebilir.

### Bilinmesi gerekenler

- **Alan adı değişikliği:** çıkış VPS'inin alan adlarını değiştirirseniz giriş sunucusundan yeniden bağlamanız gerekir.

### Yedeklemeler

Backup v3, Kaskad ayarlarını kaydeder. Giriş sunucusunda yedek geri yüklendiğinde Kaskad yapılandırması diğer 3X-UI verileriyle birlikte korunur. Update de Kaskad'ı korur; yeni kurulumda yalnızca istemcileri aktardıktan sonra Kaskad'ı tekrar yapılandırın.

</details>

<a id="-security"></a>

<a id="security"></a>

## 🔐 Güvenlik

Hizmet arayüzleri doğrudan internete açılmaz: panel, abonelikler ve ek hizmetlere nginx ve HTTPS üzerinden erişilir; dahili portlar yalnızca yereldir. Sadece DNS-over-TLS (DoT) etkinleştirirseniz ek hizmet portu 853 açılır. İstemci bağlantı portları doğası gereği açıktır: TCP ve UDP 443, AmneziaWG seçilirse ayrıca UDP 8443.

**VPS'inizi nasıl güvenceye alacağınızdan emin değil misiniz?** Kurulum sırasında gelişmiş güvenlik seçeneğini etkinleştirerek SSH kaba kuvvet saldırılarına karşı korumayı, şifreli DNS'i ve güvenlik güncellemelerini otomatik ayarlayabilirsiniz. Önce **Hızlı başlangıç** bölümündeki ayrıntıları ve gece yeniden başlatma takvimini okuyun.

**Önemli:** Sunucuya erişimi de koruyun. SSH anahtarları kullanın ve anahtarla girişin çalıştığını doğruladıktan sonra parola ile kimlik doğrulamayı kapatın. Kurulum aracı bunu otomatik yapmaz.

[VPS güvenlik kılavuzu](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

- [SSH anahtarlarını ayarlama](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-keys/)
- [SSH parola girişini kapatma](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-password/)

### Kişisel DNS

Reklam ve izleyicileri engellemek, istemcileri yönetmek ve DNS sorgularını şifrelemek için kişisel DNS sunucusu. Cihazlar DoH veya isteğe bağlı DoT kullanabilir; örneğin Android'in «Özel DNS» ayarıyla.

AdGuard Home, VPS'nin sistem DNS'inden bağımsızdır. Kurulumu VPS'nin, Xray'in veya istemci uygulamalarının DNS'ini otomatik olarak buraya yönlendirmez. Kullanmak istediğiniz cihaz veya uygulamada DNS'i ayarlayın, ardından AdGuard Home sorgu günlüğünü kontrol edin.

İzin verilen istemciler listesi yapılandırılmadıysa rastgele DoH yolu kişisel kullanım için yeterlidir. URL'yi gizli tutun: rastgele bir yolu tahmin etmek zordur, ancak bu bir kimlik doğrulama yöntemi değildir.

**DoT ve izin verilen istemciler:** DoT ClientID iletmez. Listeyi etkinleştirip DoT kullanıyorsanız `127.0.0.1` adresini ekleyin; aksi takdirde DoT yanıt vermez. Böylece sunucu adresini bilen herkes DoT kullanabilir.

[Kişisel DNS ve Android Özel DNS ayarlama](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/) · [Happ'te DoH](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh)

<a id="telegram-web-proxy-manager"></a>

<a id="telemt-web-manager"></a>

## ✈️ Telegram Web Proxy Manager

[Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager), HTTPS, kamuflaj sitesi ve geri alma destekli güncellemelerle kendi Telegram WEB Proxy sunucunuzu kurmanızı sağlayan bağımsız bir projedir.

**TWPM, 3X-UI'nin varsayılan kurulumuna dahil değildir.** Ana menüdeki 4. seçenekle yöneticiyi başlatabilir veya onay verdikten sonra ayrı olarak kurabilirsiniz. İki proje bağımsız yönetilir.

Telegram Web Proxy Manager, Ubuntu 24.04 ve 26.04 üzerinde kurulabilir.

TWPM, Telemt ile gerçek HTTPS, kendi alan adı ve aynı Nginx örneğini kullanır. Giden trafiğini mevcut Kaskad üzerinden SOCKS5 ile yönlendirecek şekilde de yapılandırabilirsiniz. TWPM'yi ayrı yedekleyin; verileri projenin Backup v3 arşivine dahil değildir.

- [Normal VPS kurulumu](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#direct-install)
- [Yurt dışı çıkış sunucusuyla Rusya VPS'sinde kurulum](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#cascade-socks)

<a id="-technical-details-and-compatibility"></a>
<a id="technical-details-and-compatibility"></a>
<a id="️-technical-details-and-compatibility"></a>

<a id="technical-details"></a>

## ⚙️ Teknik ayrıntılar ve uyumluluk

- **Sistemler:** Ubuntu 24.04, Ubuntu 26.04 ve Debian 13.
- **UFW:** 80/tcp, 443/tcp ve 443/udp portlarına izin verir (AmneziaWG seçildiğinde 8443/udp, DoT seçildiğinde 853/tcp). Installation sırasında UFW yalnızca SSH erişimi doğrulandıktan sonra etkinleştirilir; bu güvenli değilse uyarıyla kapalı kalır. Restore sonrasında yönetici UFW'yi **yalnızca ayrıca seçildiğinde** ve güvenlik kontrolleri başarılı olduğunda etkinleştirebilir. `x-ui-backup restore` komutu UFW'yi etkinleştirmez.
- **Sertifikalar:** Let's Encrypt webroot ve `certbot.timer`, nginx'i durdurmadan sertifikaları otomatik yeniler.

- **3x-ui sürümü:** kurulum aracı proje yapılandırması için doğrulanmış en yeni sürümü kullanır; bu, upstream projenin en yeni sürümü olmayabilir. Uyumlu kurulumlarda doğrulanmış 3x-ui ve Xray sürümleri için Update kullanın. İndirilen yönetici için doğrulanmış sürümden daha yeni bir panel Update'i engelleyebilir; aynı veya daha yeni Xray çekirdeği korunur. Kurulum aracı `-version <tag>` ile başka bir kararlı sürümü de kabul eder (en az v3.8.0); uyumluluk doğrulanmamışsa uyarır.

<a id="-credits--origins"></a>
<a id="credits--origins"></a>

## 🤝 Katkılar ve köken

Bu proje, mozaroc'un [3x-ui-pro](https://github.com/mozaroc/3x-ui-pro) projesini temel alır. Bu proje, [x-ui-pro](https://github.com/mozaroc/x-ui-pro) çatallanmasından doğmuş ve GFW4Fun'ın özgün [x-ui-pro](https://github.com/GFW4Fun/x-ui-pro) projesinden gelmiştir. Mevcut proje artık bağımsız olarak geliştirilmektedir. Fork sonrasında nginx/SNI yönlendirmesi ile XHTTP yapılandırması kapsamlı biçimde yeniden düzenlenmiş, TLS sertifikalarının alınması ve otomatik yenilenmesi yeniden tasarlanmış ve kurtarma/geri alma özellikli Backup / Restore v3 eklenmiştir. Ayrıca UDP/443 üzerinde Hysteria2 desteği sağlanmış ve tespit edilen güvenlik sorunları giderilmiştir. Verilerin korunduğu ve geri alma sonucunun doğrulandığı yerinde güncelleme de eklendi.

Resmî panel [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui) projesinden sağlanır. Üçüncü taraf bileşenlerin sahipleri haklarını ve mevcut lisanslarını korur.

xPROMSx tarafından geliştirilen özgün katkılar ve değişiklikler [GNU GPL-3.0-only](LICENSE) kapsamında sunulur. Copyright (C) 2026 xPROMSx contributors. Bu lisans yalnızca söz konusu materyaller üzerinde sahip olduğumuz hakları kapsar; devralınmış kodu yeniden lisanslamaz veya deponun tamamının GPL kapsamında olduğunu göstermez. Ayrıntılar için [lisans kapsamına ve üçüncü taraf bildirimlerine](THIRD_PARTY_NOTICES.md) bakın.

**Kodumuzu kullanmak istiyorsanız.** Bu projeyi kurup kullanmak için ayrıca bir şey yapmanız gerekmiyor; proje eskisi gibi ücretsiz. Kendi sürümünüzü yayımlıyor veya kodumuzu başka bir projeye aktarıyorsanız `© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx` ibaresini README dosyasında, etkileşimli bir yükleyiciniz varsa onun açılış ekranında veya ana menüsünde de gösterin. Sürümün değiştirildiğini açıkça belirtin ve çalışmalarımızı kendinize aitmiş gibi göstermeyin. Ayrıntılı koşullar: [docs/NOTICE.md](docs/NOTICE.md).

Makalelerimizi dağıtmak, çevirmek veya uyarlamak istiyorsanız şu koşulları inceleyin: [Proje içeriklerinin kullanım koşulları](https://xpromsx.github.io/3x-ui-auto-nginx/en/terms/).

<a id="windows-flag-emojis"></a>

## 🖥️ Windows 11'de ülke bayrakları

Windows 11'de **3x-ui** panelini **Chrome, Edge veya Brave** ile açtığınızda ülke bayrakları yerine iki harfli kodlar (`FI`, `DE`, `US`) görüyorsanız, küçük yan projemiz [**Flag Emojis Windows Installer**](https://github.com/xPROMSx/flag-emojis-windows-installer) size yardımcı olabilir. Bayrakların görüntülenmesini sağlar, Windows'un özgün yazı tipini korur ve yapılan değişiklikleri geri alma imkânı sunar.

<a id="-support-development"></a>
<a id="️-support-development"></a>

## 💎 VPS PREMIUM MANAGER

VPS’inizi tek bir menüden yönetin. VPS PREMIUM MANAGER, 3X-UI AUTO NGINX, XRAY AUTO LITE ve Telegram Web Proxy Manager projelerini bir araya getirir.

- Premium üyelerine özel özellikler
- Büyük güncellemelere erken erişim
- Özel topluluk ve teknik destek
- Gelecek özelliklerin seçiminde söz hakkı

Projelerin bağımsız sürümlerini abonelik olmadan ücretsiz kullanmaya devam edebilirsiniz.

[**VPS PREMIUM MANAGER hakkında daha fazla bilgi**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/)

<a id="support-development"></a>

## ❤️ Geliştirmeyi destekleyin

Bu projeyi yararlı buluyorsanız geliştirilmesine gönüllü olarak destek olabilirsiniz. Proje ve tüm özellikleri, bağışlardan bağımsız olarak ücretsiz ve açık kaynaklı kalır.

Tribute, Visa ve Mastercard kartlarını destekler. CloudTips Rus bankalarının kullanıcıları için alternatif bir yöntemdir. Bağışlar test VPS'lerinin masraflarını, yeni özellikleri ve güncel belgeleri destekler.

<div align="center">

[![Tribute ile bağış yap](https://img.shields.io/badge/Tribute%20ile%20ba%C4%9F%C4%B1%C5%9F%20yap-EA4AAA?style=for-the-badge)](https://web.tribute.tg/d/S0p)
[![Telegram'da bağış yap](https://img.shields.io/badge/Telegram'da%20ba%C4%9F%C4%B1%C5%9F%20yap-356FA8?style=for-the-badge)](https://t.me/tribute/app?startapp=dS0p)
[![Tüm destek yöntemleri](https://img.shields.io/badge/T%C3%BCm%20destek%20y%C3%B6ntemleri-355A78?style=for-the-badge)](docs/SUPPORT_TR.md)

</div>

- **🌍 Uluslararası:** [Tribute ile destekleyin (banka kartı)](https://web.tribute.tg/d/S0p)
- **🇷🇺 Rusya:** [SBP / Mir ile destekleyin (banka uygulaması)](https://pay.cloudtips.ru/p/9f240c8b)
- **Kripto paralar:** [USDT, USDC, GRAM, Bitcoin](docs/SUPPORT_TR.md#cryptocurrency).

[İngilizce web sitemizden projeyi destekleyin](https://xpromsx.github.io/3x-ui-auto-nginx/en/support/)

⭐ Kurulum aracı işinize yaradıysa başkalarının da projeyi keşfetmesi için [GitHub'da yıldız verebilirsiniz](https://github.com/xPROMSx/3x-ui-auto-nginx).

<div align="center">

**İki alan adı. Birkaç dakika. Kendi 3x-ui / Xray sunucunuz.**

[Kurulum](#installation) · [Güncelleme](#installation-vs-update) · [Belgeler](https://xpromsx.github.io/3x-ui-auto-nginx/en/) · [Sürümler](https://github.com/xPROMSx/3x-ui-auto-nginx/releases) · [Sorunlar](https://github.com/xPROMSx/3x-ui-auto-nginx/issues)

</div>
