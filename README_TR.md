<a id="automated-deployment-of-3x-ui--xray-core-on-your-own-vps"></a>
<a id="3x-ui-auto-nginx"></a>
<a id="-nereden-başlamalı"></a>

<p align="center">
<a href="README.md"><img src="docs-site/assets/readme/horizon/tab-ru.png" width="95" alt="Русский"></a><a href="README_EN.md"><img src="docs-site/assets/readme/horizon/lang-en.png" width="85" alt="English"></a><a href="README_ZH_CN.md"><img src="docs-site/assets/readme/horizon/lang-zh.png" width="90" alt="简体中文"></a><a href="README_ES.md"><img src="docs-site/assets/readme/horizon/lang-es.png" width="80" alt="Español"></a><a href="#3x-ui-auto-nginx"><img src="docs-site/assets/readme/horizon/tab-tr.png" width="69" alt="Türkçe"></a><a href="README_AR.md"><img src="docs-site/assets/readme/horizon/lang-ar.png" width="62" alt="العربية"></a><a href="README_FA.md"><img src="docs-site/assets/readme/horizon/lang-fa.png" width="61" alt="فارسی"></a>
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
<a id="kendi-vps-sunucunuzda-otomatik-3x-ui--xray-core-kurulumu"></a>
<a id="kendi-vps-sunucunuzda-nginx-ile-otomatik-3x-ui-ve-xray-kurulumu"></a>
<a id="-neden-bu-proje"></a>
<a id="why-this-project"></a>

<a id="tek-abonelikle-üç-bağlantı-seçeneği"></a>

## VPS'inizde 3X-UI panelli kendi proxy sunucunuz

Ücretsiz **AUTO NGINX** yöneticisi 3X-UI, Xray ve Nginx'i kurar, HTTPS dahil tüm gerekli ayarları yapar. Tek abonelik bağlantısıyla üç hazır profil arasından seçim yapabilirsiniz: **VLESS REALITY**, **XHTTP** ve **Hysteria2**.

**Daha fazla seçenek mi istiyorsunuz?** Kurulum sırasında **AmneziaWG 3.1**, **XTLS Vision**, **VLESS WebSocket** ve **Trojan gRPC** ekleyebilirsiniz. Ayrıca GET istekleri ve ek VLESS ML-KEM-768 şifrelemesi için önceden yapılandırılmış **CDN için XHTTP** profilini de seçebilirsiniz.

[Protokoller ve bağlantı seçenekleri hakkında ayrıntılar ↗](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<p align="center">
<a href="#cover-sites"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-wall-phone.png" /><img src="docs-site/assets/readme/horizon/en-wall.png" width="50%" alt="Cover sites. 2,592 design and content options"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-tower-phone.png" /><img src="docs-site/assets/readme/horizon/en-tower.png" width="50%" alt="VPS security. HTTPS, UFW and rate limits"></picture></a><br>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-bridge-phone.png" /><img src="docs-site/assets/readme/horizon/en-bridge.png" width="50%" alt="Cascade. Link two servers and choose a route"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-globe-phone.png" /><img src="docs-site/assets/readme/horizon/en-globe.png" width="50%" alt="Personal DNS with AdGuard Home"></picture></a>
</p>

<a id="neler-elde-edersiniz"></a>

<details>
<summary><strong>AUTO NGINX ile başka neler yapabilirsiniz?</strong></summary>

3X-UI panelinde kullanıcı ekleyebilir, trafik kotası ve erişim süresi belirleyebilirsiniz. Kullanıcılar aboneliği yenilediklerinde yeni bağlantıları uygulamada görür.

AUTO NGINX menüsünden yeniden kurulum yapmadan alan adlarını değiştirebilir, [yedek alabilir](#backup--restore) ve [Telegram Web Proxy Manager](#telegram-web-proxy-manager) uygulamasını açabilirsiniz.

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
<a id="-hızlı-başlangıç"></a>
<a id="-quick-start"></a>
<a id="quick-start"></a>

## <img src="docs-site/assets/readme/horizon/chapter-install.png" width="32" alt=""> Yeni bir VPS'e kurulum

**Bir alan adına** ve amd64 (x86_64) mimarisinde Ubuntu 24.04, Ubuntu 26.04 veya Debian 13 yüklü **temiz bir VPS'e** ihtiyacınız var. İlk kez kurulum yapıyorsanız [VPS seçimi ve alan adı ayarları rehberini](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/vps-domain/) inceleyin. Rehberler ve aşağıdaki menü adları İngilizcedir.

1. İki alt alan adını sunucunun IP adresine yönlendirin. Örneğin panel ve abonelikler için `panel.example.com`, REALITY için `edge.example.com` kullanın. İki ayrı alan adı da kullanabilirsiniz.
2. Sağlayıcınız gelen trafiği kısıtlıyorsa TCP 80 ve 443 ile UDP 443 bağlantı noktalarını açın. [Tüm gereksinimler](#technical-details).
3. `root` olarak [VPS'e SSH ile bağlanın](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-ssh). Sudo yetkili bir kullanıcıyla oturum açtıysanız sunucuda `sudo -i` komutunu çalıştırın.

**VPS terminalinde aşağıdaki komutu çalıştırın.** İlk olarak dil seçimi açılır.

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

> [!CAUTION]
> **AUTO NGINX zaten kuruluysa [sunucu bakımı](#installation-vs-update) bölümüne geçin.** Yeniden kurulumu onaylarsanız proje ayarları ve 3X-UI veritabanı silinir.

Yeni VPS'te önce **1. English**, ardından **1. Installation** seçeneğini seçin. Cihazınızı hemen bağlamak için istemci ve abonelik oluşturma sorusuna `Y` yanıtını verin. Sonuç raporu görünene kadar terminali kapatmayın.

<a id="installation-options"></a>
<a id="kurulum-seçenekleri"></a>
<a id="1--3x-ui-panel-alan-adı"></a>
<a id="2-️-vless-reality-alan-adı"></a>
<a id="3--gelişmiş-vps-güvenliği"></a>
<a id="5--rus-siteleri-için-cloudflare-warp"></a>
<a id="7--otomatik-istemci-ve-abonelik-oluşturma"></a>
<a id="8--otomatik-istemci-ve-abonelik-oluşturma"></a>
<a id="8--automatic-client-and-subscription"></a>

<details>
<summary><strong>Kurulumdaki yedi soruya nasıl yanıt verilir?</strong></summary>

Tek bir VPS'e ilk kurulum için şu ayarlarla başlayabilirsiniz.

| Soru | Önerilen seçenek |
| --- | --- |
| 1. Panel alan adı | İlk alt alan adı, örneğin `panel.example.com` |
| 2. REALITY alan adı | İkinci alt alan adı, örneğin `edge.example.com` |
| 3. VPS güvenliği artırılsın mı? | `Y` ile Fail2ban, şifreli DNS ve otomatik güvenlik güncellemeleri açılır. Gerekirse sunucu, etkin bağlantılar olsa bile kendi yerel saatiyle 04:38'de yeniden başlar. |
| 4. Başka bağlantılar eklensin mi? | `N` ile üç temel profil kalır. [Ek profilleri inceleyin](#connection-profiles). |
| 5. Cloudflare WARP kullanılsın mı? | Belirli Rus sitelerine Cloudflare üzerinden erişmeniz gerekmiyorsa varsayılan `N` yanıtını koruyun. **Zincirin giriş sunucusunda `N` seçin.** |
| 6. AdGuard Home kurulsun mu? | Yalnızca proxy için `N` seçin. Reklamları filtrelemek için `Y` seçip [kişisel DNS](#personal-dns) ayarlarını yapın. |
| 7. İstemci ve abonelik oluşturulsun mu? | Hemen bağlantı almak için `Y`, istemcileri yedekten aktarmak için `N` seçin. |

WARP'ı açarsanız kurulum programı Cloudflare'a cihaz kaydeder ve hizmet koşullarını kabul eder. Bazı siteler yavaşlayabilir veya açılmayabilir.

</details>

**Panelin tam adresini, kullanıcı adını ve parolayı** kaydedin. İstemci oluşturduysanız abonelik bağlantısını da saklayın. Bu bilgileri paylaşmayın. Kurulum programı isterse VPS'i elle yeniden başlatın.

<a id="device-setup"></a>

### Telefon veya bilgisayar bağlama

1. [Cihazınıza uygun bir uygulama seçin](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/clients/). Kurulum raporundaki abonelik bağlantısını uygulamaya ekleyin.
2. Aboneliği yenileyin, bir profil seçin ve bağlanın.
3. Proxy üzerinden bir site açın. 3X-UI panelinde istemcinin trafik sayacının arttığını doğrulayın.

<details>
<summary><strong>Panel adresini ve abonelik bağlantısını nerede bulabilirim?</strong></summary>

Alan adından sonraki yol dahil panelin tam adresini açın. Normal bir web sitesi görürseniz **6. My server details** bölümünden adresi kontrol edin. Burada kullanıcı adı görünür, parola gösterilmez.

İstemci oluşturmadıysanız 3X-UI panelindeki istemci listesinden yeni bir istemci ekleyin. **Email** alanına bir ad yazın, izin vereceğiniz gelen bağlantıları seçip kaydedin.

Listeden istemciyi seçin ve abonelik bağlantılarını açarak adresi kopyalayın.

</details>

<details>
<summary><strong>Kurulum tamamlanmadı veya bağlantı kurulamıyor</strong></summary>

Rapor `PARTIAL` gösteriyorsa **Core stack** satırını ve uyarıyı okuyun. Nedeni bulmadan kurulumu tekrarlamayın. [Kurulum sonucunu kontrol edin](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-check).

Panel açılıyorsa Xray'in çalıştığından emin olun. Aboneliği yenileyip başka bir profil deneyin. Alan adlarını ve bağlantı noktalarını [kurulum rehberiyle](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/) karşılaştırın.

</details>

<a id="download-manager"></a>
<a id="sunucu-için-tek-yönetici"></a>
<a id="-güncelleme-veya-yeni-sürüme-geçiş"></a>
<a id="installation-vs-update"></a>

## <img src="docs-site/assets/readme/horizon/chapter-service.png" width="32" alt=""> Çalışan sunucunun bakımı

SSH ile bağlanıp güncel menüyü açmak için komutu `root` olarak çalıştırın. Yöneticiyi açmak sunucu ayarlarını değiştirmez.

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

**1. English** seçeneğini seçin. **Çalışan sunucuda 1. Installation adımını atlayın.** Yeniden kurulumu onaylamak proje ayarlarını ve 3X-UI veritabanını siler.


<details>
<summary><strong>AUTO NGINX menüsünde hangi işlem nerede?</strong></summary>

- **2. Change Domains** ile panel ve REALITY alan adlarını değiştirin.
- **3. Backups** ile [ayarları yedekleyin veya istemcileri taşıyın](#backup--restore).
- **4. Telegram Web Proxy Manager** ile [Telegram proxy yöneticisini](#telegram-web-proxy-manager) açın.
- **5. Cascade** ile [iki VPS'i birbirine bağlayın](#cascade).
- **6. My server details** bölümünde hizmet adreslerini ve kullanıcı adlarını görüntüleyin.
- **7. VPS PREMIUM MANAGER** ile [VPM'e geçişe hazırlanın](#vps-premium-manager).

</details>

<a id="update-in-place"></a>
<a id="projeyi-güncelleme"></a>
<a id="updating-the-project"></a>
<a id="yeniden-kurmadan-güncelleme"></a>

<details>
<summary><strong>3X-UI panelini veya Xray çekirdeğini güncelleme</strong></summary>

Önce [yedek alın](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#create-backup) ve arşivi VPS dışında saklayın. Güncelleme sırasında bağlantı kısa süreliğine kesilebilir.

- **3X-UI paneli.** VPS terminalinde `root` olarak `x-ui` komutunu çalıştırın ve panel güncellemesini seçin.
- **Xray çekirdeği.** 3X-UI web panelinde istediğiniz çekirdek sürümünü seçin.

Bileşenleri tek tek güncelleyin. Her değişiklikten sonra panele giriş yapın ve mevcut bağlantınızla bir site açın.

[Panel ve çekirdek güncellemesi](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#components) · [Proje güncellemesi yarıda kalırsa](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#update-error)

</details>

<a id="change-domains"></a>
<a id="-alan-adlarını-değiştirme"></a>

<details>
<summary><strong>Yeniden kurmadan alan adını değiştirme</strong></summary>

Yeni alan adını VPS'e yönlendirin. Sertifika için TCP 80'in erişilebilir olduğunu doğrulayın. **2. Change Domains** bölümünde paneli, REALITY'yi veya her ikisini seçin.

Yönetici yedek alır ve sertifikaları ayarlar. İstemciler ve istatistikler korunur. Panel alan adı değişirse abonelik adresleri de değişir. Yeni adresleri **6. My server details** bölümünde kontrol edip cihazlarda güncelleyin.

`ROLLBACK_UNVERIFIED` görürseniz arşivi ve kurtarma dosyalarını saklayın. Sunucunun durumunu kontrol etmeden yeniden denemeyin.

[Alan adını adım adım değiştirin](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/) · [Hata sonrası kurtarma](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/#domain-error)

</details>

<a id="backup--restore"></a>
<a id="backup-restore"></a>
<a id="-yedekleme-ve-geri-yükleme"></a>
<a id="yedeklemeler"></a>
<a id="-backup--restore"></a>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-stone-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-stone.png" width="100%" alt="Backup and restore guide">
</picture></a>
</p>

**3. Backups → 1. Create backup** seçeneğini kullanın. **Archive created and verified** mesajını gördüğünüzde [arşivi bilgisayarınıza kopyalayın](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#download-backup). Sunucudaki yedekler `/var/backups/x-ui/` dizinindedir. Parola ve anahtar içerdikleri için güvenli bir yerde saklayın.

<a id="restore-on-new-vps"></a>
<a id="yeni-bir-vpse-geri-yükleme"></a>
<a id="recovery-on-a-new-vps"></a>

<details>
<summary><strong>AUTO NGINX kurulumunun tamamını başka bir VPS'e taşıma</strong></summary>

1. Aynı işletim sistemi, sürüm ve mimariye sahip temiz bir VPS hazırlayın. **Önceden AUTO NGINX kurmanız gerekmez.**
2. Backup v3 arşivini yeni VPS'e yükleyin, [yöneticiyi açın](#download-manager) ve **3. Backups → 3. Restore backup** seçeneğini seçin.
3. Onaylamadan önce sistemi, mimariyi ve bileşen listesini kontrol edin. Geri yükleme hedef VPS'teki proje verilerinin üzerine yazar. Yönetici sistem güncellemelerini bekliyorsa sunucuyu yeniden başlatmayın.
4. Alan adlarını yeni IP'ye yönlendirin. Panele giriş yapmayı ve cihazdan bağlanmayı deneyin.

Hedefte Telegram Web Proxy Manager kuruluysa tam geri yükleme engellenir. Telegram proxy ayarlarını ayrıca yedekleyin.

[Tam geri yükleme](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore) · [Aynı VPS'te geri yükleme](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#same-host-restore)

</details>

<a id="update-from-2x"></a>
<a id="restore-clients"></a>
<a id="2x-sürümünden-geçiş"></a>
<a id="i̇stemcileri-ve-abonelikleri-geri-yükleme"></a>

<details>
<summary><strong>İstemcileri yeni bir AUTO NGINX kurulumuna aktarma</strong></summary>

1. Backup v3 arşivini bilgisayarınıza kaydedin. Eski bağlantıların çalışması için panel alan adını ve abonelik türlerini koruyun.
2. [Yeni kurulum](#installation) sırasında ilk istemciyi oluşturma sorusuna `N` yanıtını verin. Arşivi VPS'e yükleyin.
3. **3. Backups → 4. Restore clients and subscriptions** seçeneğini kullanın. Raporu, her istemcinin erişebildiği bağlantıları ve eski abonelik adreslerini kontrol edin.

İstemcilere yeni kurulumdaki uyumlu ve etkin tüm yerel gelen bağlantılar atanır. Kişiye özel atamaları panelde gözden geçirin. Yönlendirmeyi ve sunucu zincirini yeniden yapılandırın.

[Yeniden kuruluma hazırlık](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall) · [Adım adım istemci aktarımı](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients)

</details>

[İstemcileri VPM'e taşıyın →](#vps-premium-manager)

<a id="cascade"></a>
<a id="-i̇ki-sunuculu-kaskad"></a>
<a id="gerekenler"></a>
<a id="1-çıkış-sunucusunda-anahtar-oluşturma"></a>
<a id="2-giriş-sunucusunu-bağlama"></a>
<a id="3-durumu-kontrol-etme"></a>
<a id="4-kaskad-bağlantısını-kesme"></a>
<a id="bilinmesi-gerekenler"></a>

## <img src="docs-site/assets/readme/horizon/chapter-routes.png" width="32" alt=""> İki VPS'i zincirleme bağlama

<p align="center">
<picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-paths-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-paths.png" width="100%" alt="Traffic to Russian sites goes directly from the entry VPS. Other eligible traffic goes through the exit VPS.">
</picture>
</p>

Cihazınız giriş VPS'ine bağlanır. Varsayılan olarak bu sunucu Rus sitelerine doğrudan erişir, zincire dahil diğer trafiği çıkış VPS'ine yönlendirir.

**Giriş VPS'inde** WARP'ı kapatın. Çıkış sunucusunda açık kalabilir.

<details>
<summary><strong>Sunucuları bağlama ve rotayı kontrol etme</strong></summary>


Her iki 3X-UI paneline de erişebildiğinizi kontrol edin. İki sunucuyu ayrı ayrı yedekleyin. Her ikisinde de [yöneticiyi açın](#installation-vs-update) ve **5. Cascade** seçeneğine girin.

1. Çıkış VPS'inde **1. Create key (exit server)** seçeneğini kullanın. `vless://` bağlantısını kopyalayın. Erişim sağladığı için gizli tutun.
2. Giriş VPS'inde **2. Connect exit server (entry server)** seçeneğini açıp bağlantıyı yapıştırın. Kısa süreli bir kesinti olabilir.
3. İki sunucuda da **3. Status** bölümünü açın. Giriş VPS'ine bağlanın ve çıkış sunucusu üzerinden açılması gereken bir sitede genel IP adresinizi kontrol edin.

**Bağlantıyı kesmeden önce** yük dengeleyici kullanıyorsanız [zinciri ayarlarından çıkarın](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/). Giriş sunucusunda **4. Disable** seçeneğini kullanın. Çıkışı yalnızca başka sunucular kullanmıyorsa devre dışı bırakın.

AmneziaWG trafiği zincirden geçmez. Özel kurallar rotayı değiştirebilir. Otomatik geçiş için yedek çıkış ve yük dengeleyici gerekir.

[Zincir kurulumu](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) · [Yönlendirme](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/routing/) · [Başka bir çıkış sunucusu](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/import-reality/)

</details>

<a id="services"></a>

## <img src="docs-site/assets/readme/horizon/chapter-network.png" width="32" alt=""> Bağlantılar ve hizmetler

<a id="-connection-profiles"></a>
<a id="4--ek-bağlantılar"></a>
<a id="41-websocket-ve-trojan-grpc"></a>
<a id="44--cdn-için-vless--xhttp"></a>
<a id="-bağlantı-profilleri"></a>
<a id="abonelikler"></a>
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
<summary><strong>Ek bağlantı profillerini seçme</strong></summary>

Başlangıçta **VLESS REALITY, VLESS XHTTP ve Hysteria2** yeterlidir. Panelden profilleri değiştirdiğinizde uygulamadaki aboneliği yenileyin.

| Ek profil | Gereksinimler |
| --- | --- |
| VLESS WebSocket ve Trojan gRPC | Kurulum sırasında birlikte etkinleştirilir |
| VLESS XTLS Vision | VPS'e yönlendirilmiş üçüncü bir alan adı |
| AmneziaWG 3.1 | Panelde ayrı bir istemci ve açık UDP 8443 bağlantı noktası |
| CDN için XHTTP | CDN sağlayıcınızda ayarları yapın. Başlangıçta kapalı olan profili etkinleştirip istemciye atayın. |

Kullanmadığınız hazır bağlantıları **panelde devre dışı bırakın**. Bağlantıları ve ilişkili Host kayıtlarını silmeyin. Yönetici bunları alan adı değişiminde kullanır.

[Profiller ve WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/) · [Panelde neleri değiştirebilirsiniz?](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes)

</details>

<a id="cover-sites"></a>
<a id="-kamuflaj-siteleri-ve-http3"></a>
<a id="1--3x-ui-panel-domain"></a>
<a id="2--vless-reality-domain"></a>
<a id="2-️-vless-reality-domain"></a>

<details>
<summary><strong>Panel ve REALITY alan adlarındaki karşılama siteleri</strong></summary>

Her alan adı için görselleri ve menüleri olan, birden fazla sayfadan oluşan ayrı bir site hazırlanır. Kurulum programı 2.592 metin ve tasarım birleşiminden seçim yapar.

REALITY alan adında HTTPS ve HTTP/3 üzerinden aynı site görünür. Panele girmek için **6. My server details** bölümündeki tam adresi kullanın.

Nginx istek sıklığını yalnızca herkese açık sayfalarda sınırlar. Proxy, panel ve abonelikler bu sınırın dışındadır.

</details>

<a id="nodes"></a>
<a id="-3x-ui-düğümleriyle-birden-çok-vpsyi-yönetme"></a>

<details>
<summary><strong>Tek panelden birden fazla VPS yönetme</strong></summary>

[Diğer sunucuları 3X-UI düğümü olarak ekleyin](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/nodes/). Böylece istemcileri tek panelden yönetebilir, farklı VPS bağlantılarını tek abonelikte birleştirebilirsiniz. Zincir kurmanız gerekmez.

Eski profilleri kapatmadan önce yenilerini uygulamada deneyin.

</details>

<a id="personal-dns"></a>
<a id="6-️-adguard-home--dns-over-https-ve-dns-over-tls"></a>
<a id="kişisel-dns"></a>
<a id="7--adguard-home--dns-over-https"></a>
<a id="6--adguard-home--dns-over-https"></a>
<a id="61-dns-over-tls-dot"></a>

<details>
<summary><strong>AdGuard Home ile kişisel DNS</strong></summary>

Reklamları filtrelemek için kurulumda AdGuard Home'u açın. Yönetici parolasını ve kişisel DNS-over-HTTPS (DoH) adresinizi kaydedin. Adresi cihaz veya uygulama ayarlarına girin ve paylaşmayın.

Android'de Özel DNS için DNS-over-TLS (DoT) açabilirsiniz. Bu işlem TCP 853'ü açar. **Sunucu adresini bilen herkes sorgu gönderebilir.** Yalnızca DoH kullanıyorsanız DoT kapalı kalsın.

[AdGuard Home kurulumu](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/) · [Happ'te DoH](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh) · [Android'de Özel DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#device-dot)

</details>

<a id="telemt-web-manager"></a>
<a id="telegram-web-proxy-manager"></a>
<a id="️-telegram-web-proxy-manager"></a>

<details>
<summary><strong>Telegram proxy kurulumu</strong></summary>

Ubuntu 24.04 veya 26.04'te önce AUTO NGINX kurun. Ana menüde **4. Telegram Web Proxy Manager** seçeneğini açın ve [Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager) uygulamasının son kararlı sürümünü kurmayı onaylayın.

Telegram proxy ayarlarını ayrıca yedekleyin. AUTO NGINX arşivine dahil değildir.

[Standart kurulum](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#direct-install) · [Rusya'daki VPS için yurt dışı çıkışı](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#cascade-socks)

</details>

<a id="windows-flag-emojis"></a>
<a id="️-windows-11de-ülke-bayrakları"></a>

<details>
<summary><strong>Windows 11'de ülke bayraklarını gösterme</strong></summary>

Chrome, Edge veya Brave'de bayraklar yerine `FI` ya da `DE` görünüyorsa [Flag Emojis Windows Installer](https://github.com/xPROMSx/flag-emojis-windows-installer) aracını kullanın. Eski yazı tipine geri dönebilirsiniz.

</details>

<a id="-security"></a>
<a id="-güvenlik"></a>
<a id="security"></a>
<a id="3--enhanced-vps-security"></a>

## <img src="docs-site/assets/readme/horizon/chapter-security.png" width="32" alt=""> Güvenlik ve SSH erişimi

AUTO NGINX, HTTPS ve otomatik sertifika yenilemeyi yapılandırır. SSH ile nasıl oturum açacağınızı siz seçersiniz.

1. [SSH anahtarıyla girişi ayarlayın](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-keys/).
2. Mevcut oturumu açık tutun. Yeni bir terminal penceresinde anahtarla girişi deneyin.
3. Giriş başarılıysa ve artık gerek duymuyorsanız [parolayla girişi kapatın](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-password/).

<a id="technical-details"></a>
<a id="️-teknik-ayrıntılar-ve-uyumluluk"></a>
<a id="-technical-details-and-compatibility"></a>
<a id="technical-details-and-compatibility"></a>
<a id="️-technical-details-and-compatibility"></a>

<details>
<summary><strong>Sistem gereksinimleri, bağlantı noktaları ve koruma</strong></summary>

- **Sistem.** amd64 (x86_64) için Ubuntu 24.04, Ubuntu 26.04 veya Debian 13.
- **Bağlantı noktaları.** TCP 80 ve 443 ile UDP 443 gereklidir. Sağlayıcınız erişimi kısıtlıyorsa AmneziaWG için UDP 8443'ü, DoT için TCP 853'ü de açın.
- **Güvenlik duvarı.** Kurulum programı UFW'yi açmadan önce SSH erişimini denetler. Erişimin süreceğini doğrulayamazsa sizi uyarır ve UFW'yi kapalı bırakır.
- **Ek koruma.** İsteğe bağlı olarak Fail2ban, VPS için şifreli DNS ve otomatik güvenlik güncellemeleri açılabilir. Yeniden başlatma etkin bağlantıları kesebilir.

[VPS güvenliği hakkında daha fazla bilgi](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

</details>

<details>
<summary><strong>İngilizce AUTO NGINX rehberleri</strong></summary>

- [İlk kurulum ve alan adı ayarları](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/)
- [Sunucu bakımı](#installation-vs-update)
- [Telefon veya bilgisayar bağlama](#device-setup)
- [Yedekleme ve istemci aktarımı](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/)
- [Telegram proxy kurulumu](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/)
- [VPM'e geçiş ve istemci aktarımı](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/)
- [Tüm AUTO NGINX ve 3X-UI rehberleri](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/)

</details>

<a id="-vps-premium-manager"></a>
<a id="vps-premium-manager"></a>

## <img src="docs-site/assets/readme/horizon/chapter-premium.png" width="32" alt=""> AUTO NGINX'ten VPM'e geçiş

**VPS PREMIUM MANAGER** ile proxy ve DNS hizmetlerini tek menüden yönetin. 3X-UI ve Xray'i ayrı ayrı güncelleyin, kişisel Telegram proxy bağlantıları oluşturun ve tüm uygulamaları tek arşivde yedekleyin. VPM ücretli abonelik gerektirir.

[AUTO ile karşılaştırın](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#compare) · [Tarayıcıda deneyin](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo)

<a id="transfer-to-vpm"></a>

### Abonelik bağlantılarını koruma

VPM'de 3X-UI kurulurken istemcileri AUTO NGINX yedeğinden aktarın. Kotalar ve erişim süreleri korunur. Eski panel alan adını VPM sunucusuna yönlendirirseniz kullanıcıların aboneliği yenilemesi yeterlidir.

[**İstemcileri VPM'e taşıma rehberi →**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#auto)

<details>
<summary><strong>Taşınmadan önce</strong></summary>

AUTO NGINX 3.1.0 veya daha yeni bir sürümle oluşturulmuş Backup v3 arşivi gerekir. Güncel menüde **7. VPS PREMIUM MANAGER → 1. Prepare to transfer clients from AUTO NGINX** seçeneğini kullanın. Arşivi bilgisayarınıza kaydedin.

Ubuntu 24.04 veya 26.04 (amd64) yüklü temiz bir VPS, genel IPv4 adresi, alan adının DNS ayarlarına erişim ve `root` olarak SSH erişimi hazırlayın.

**Kişiye özel kısıtlamaları önceden kaydedin.** Başlangıçta tüm istemcilere aynı bağlantılar atanır. Atamaları gözden geçirin, kısıtlamaları geri yükleyin, zinciri ve özel yönlendirme kurallarını yeniden ayarlayın.

İstemciler yalnızca panel kurulurken aktarılabilir. İkinci bir VPS'te [DNS'i değiştirmeden arşivi test edebilirsiniz](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#check). Mevcut VPS'e Ubuntu'yu yeniden kurmak verileri siler. Önce yedeği ve gerekli dosyaları bilgisayarınıza kaydedin.

</details>

<a id="️-geliştirmeyi-destekleyin"></a>
<a id="-support-development"></a>
<a id="support-development"></a>
<a id="️-support-development"></a>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/support/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-sail-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-sail.png" width="100%" alt="Support the project. Ways to donate">
</picture></a>
</p>

Desteğiniz, yeni sürümleri yayımlamadan önce denediğimiz test sunucularının giderlerini karşılamaya yardımcı olur.

- **Rusya'da** [CloudTips](https://pay.cloudtips.ru/p/9f240c8b) üzerinden SBP, Mir kartı veya banka uygulamanızı kullanabilirsiniz.
- **Diğer ülkelerde** [Tribute](https://web.tribute.tg/d/S0p) üzerinden kartla bağış yapabilirsiniz.
- **Kripto para** ile destek için [USDT, USDC, GRAM veya Bitcoin](docs/SUPPORT_TR.md#cryptocurrency) kullanabilirsiniz.

Ayrıca [GitHub'da projeye yıldız verebilir](https://github.com/xPROMSx/3x-ui-auto-nginx), projeyi paylaşabilir veya [hata bildirebilirsiniz](https://github.com/xPROMSx/3x-ui-auto-nginx/issues).

<a id="-credits--origins"></a>
<a id="-katkılar-ve-köken"></a>
<a id="credits--origins"></a>

<details>
<summary><strong>Katkıda bulunanlar ve lisanslar</strong></summary>

AUTO NGINX, [mozaroc/3x-ui-pro](https://github.com/mozaroc/3x-ui-pro) temelinde bağımsız olarak geliştirilmektedir. Projenin kökeni [mozaroc/x-ui-pro](https://github.com/mozaroc/x-ui-pro) ve ilk [GFW4Fun/x-ui-pro](https://github.com/GFW4Fun/x-ui-pro) projesine dayanır.

Resmî panel [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui) projesinden sağlanır. Üçüncü taraf bileşenlerin sahipleri haklarını ve mevcut lisanslarını korur.

xPROMSx tarafından geliştirilen özgün katkılar ve değişiklikler [GNU GPL-3.0-only](LICENSE) kapsamında sunulur. Copyright (C) 2026 xPROMSx contributors. Bu lisans yalnızca söz konusu materyaller üzerinde sahip olduğumuz hakları kapsar; devralınmış kodu yeniden lisanslamaz veya deponun tamamının GPL kapsamında olduğunu göstermez. Ayrıntılar için [lisans kapsamına ve üçüncü taraf bildirimlerine](THIRD_PARTY_NOTICES.md) bakın.

**Kodumuzu kullanmak istiyorsanız.** Bu projeyi kurup kullanmak için ayrıca bir şey yapmanız gerekmiyor; proje eskisi gibi ücretsiz. Kendi sürümünüzü yayımlıyor veya kodumuzu başka bir projeye aktarıyorsanız `© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx` ibaresini README dosyasında, etkileşimli bir yükleyiciniz varsa onun açılış ekranında veya ana menüsünde de gösterin. Sürümün değiştirildiğini açıkça belirtin ve çalışmalarımızı kendinize aitmiş gibi göstermeyin. Ayrıntılı koşullar: [docs/NOTICE.md](docs/NOTICE.md).

Makalelerimizi dağıtmak, çevirmek veya uyarlamak istiyorsanız şu koşulları inceleyin: [Proje içeriklerinin kullanım koşulları](https://xpromsx.github.io/3x-ui-auto-nginx/en/terms/).

</details>

---

<div align="center">

[Kurulum](#installation) · [Bakım](#installation-vs-update) · [Belgeler](https://xpromsx.github.io/3x-ui-auto-nginx/en/) · [Sürümler](https://github.com/xPROMSx/3x-ui-auto-nginx/releases) · [Sorunlar](https://github.com/xPROMSx/3x-ui-auto-nginx/issues) · [Başa dön](#3x-ui-auto-nginx)

</div>
