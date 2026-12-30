#!/bin/bash
# The tethered kernel already contains the iOS 6 jailbreak policy patches.
# Seed Data once, then run the jailbreak startup tasks once on every boot.
set -e
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
SEED=/private/project5c-jailbreak/seed
MARKER=/private/var/.project5c-jailbreak-initialized
SEEDED=/private/var/.project5c-jailbreak-seeded
# Refuse to initialize into the unmounted System-side mount point.
ready=no
for ((attempt=0; attempt<120; attempt++)); do
    if /sbin/mount | /bin/grep -q ' on /private/var '; then ready=yes; break; fi
    /bin/sleep 1
done
[ "$ready" = yes ] || exit 1
/sbin/mount -u -o rw,suid,dev /
if [ ! -f "$SEEDED" ]; then
    [ -d "$SEED/lib/dpkg" ] || exit 1
    /bin/cp -Rp "$SEED/." /private/var/
    /bin/chown -R 0:0 /private/var/lib /private/var/root/Media/Cydia
    /bin/touch "$SEEDED"
fi
# Preinstalled root certificates: copied once, before anything goes online.
if [ -f /usr/share/5c6-TrustStore.sqlite3 ] && [ ! -f /private/var/.5c6-certs ]; then
    /bin/mkdir -p /private/var/Keychains
    if /bin/cp /usr/share/5c6-TrustStore.sqlite3 /private/var/Keychains/TrustStore.sqlite3; then
        /bin/chmod 644 /private/var/Keychains/TrustStore.sqlite3
        /bin/touch /private/var/.5c6-certs
    fi
fi
if [ ! -f "$MARKER" ]; then
    # Extra Cydia sources, added once on first boot.
    /bin/mkdir -p /private/etc/apt/sources.list.d
    printf 'deb %s ./\n' http://cydia.skyglow.es/ https://techbygage.github.io/repo/ > /private/etc/apt/sources.list.d/5c6-fixed.list
    # startup removes AutoInstall packages even if dpkg fails. Restore only
    # these packages for a retry, without overwriting the live dpkg database.
    /bin/mkdir -p /private/var/root/Media/Cydia/AutoInstall
    /bin/cp -p "$SEED"/root/Media/Cydia/AutoInstall/*.deb /private/var/root/Media/Cydia/AutoInstall/
    /usr/libexec/cydia/startup
    [ "$(/usr/bin/dpkg-query -W -f='${Status}' mobilesubstrate)" = 'install ok installed' ]
    [ -x /usr/libexec/substrate ]
    /bin/touch "$MARKER"
fi
# Match Kit's post-patch startup: rc.d scripts, then third-party launchd jobs.
# The Substrate package normally provides /etc/rc.d/substrate.
failed=no
if [ ! -x /etc/rc.d/substrate ]; then /usr/libexec/substrate || failed=yes; fi
for script in /etc/rc.d/*; do
    [ -f "$script" ] && [ -x "$script" ] || continue
    "$script" || failed=yes
done
if [ -d /Library/LaunchDaemons ]; then
    # launchctl also reports already-loaded jobs as an error.
    /bin/launchctl load /Library/LaunchDaemons || true
fi
[ "$failed" = no ] || exit 1
# Block over-the-air updates, so iOS 6 is not offered a newer system.
for job in com.apple.softwareupdateservicesd com.apple.mobile.softwareupdated; do
    [ ! -f "/System/Library/LaunchDaemons/$job.plist" ] || /bin/launchctl unload -w "/System/Library/LaunchDaemons/$job.plist" || true
done
# Extra tweaks need the internet. Anything that fails (no Wi-Fi yet) is tried
# again on the next boot and never blocks the jailbreak startup.
EXTRAS=/private/var/.5c6fixes-installed-v2
if [ ! -f "$EXTRAS" ]; then
    for ((attempt=0; attempt<10; attempt++)); do
        if apt-get update && apt-get install -y --force-yes preferenceloader && dpkg -i /usr/share/5c6fixes.deb; then
            done_all=yes
            # Weather & Stocks: look up its package ID in the SkyGlow list.
            weather=$(/usr/bin/awk '$1=="Package:"{p=$2} $1=="Name:" && /Weather/{print p; exit}' /var/lib/apt/lists/cydia.skyglow.es*Packages) || weather=
            [ -n "$weather" ] || done_all=no
            for package in com.skyglow.tlsfix com.skyglow.mapsx com.skyglow.itunesstorex $weather; do
                apt-get install -y --force-yes "$package" || done_all=no
            done
            if [ "$done_all" = yes ]; then /bin/touch "$EXTRAS"; break; fi
        fi
        /bin/sleep 30
    done
fi
# Remove this loaded job only for the current launchd lifetime. Its System
# plist remains enabled and is loaded again at the next boot. Failed runs
# retain the job and its StartInterval retry, without a persistent boot marker.
exec /bin/launchctl remove org.project5c.jailbreak
