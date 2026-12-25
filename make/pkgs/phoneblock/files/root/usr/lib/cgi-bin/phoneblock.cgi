#!/bin/sh

. /usr/lib/libmodcgi.sh

lan_ip=$(ip -4 addr show dev lan | awk '/inet / && $NF == "lan" { split($2, a, "/"); print a[1]; exit }')

check "$PHONEBLOCK_LOG" yes:log

sec_begin "$(lang de:"Starttyp" en:"Start type")"
cgi_print_radiogroup_service_starttype "enabled" "$PHONEBLOCK_ENABLED" "" "" 0
sec_end

# Status: PhoneBlock itself (runs in its own network namespace on 169.254.82.2)
# and the parts the init script sets up for it.
pb=http://169.254.82.2:8082
status=$(wget -q -T 2 -O - $pb/api/status 2>/dev/null)
yesno() { [ "$1" = true ] && echo "$(lang de:"ja" en:"yes")" || echo "$(lang de:"nein" en:"no")"; }
ago() {
	local s=$1
	if [ -z "$s" ] || [ "$s" -lt 0 ] 2>/dev/null; then echo "$(lang de:"noch nie" en:"never")"
	elif [ "$s" -lt 3600 ]; then echo "$(lang de:"vor" en:"") $((s / 60)) min$(lang de:"" en:" ago")"
	elif [ "$s" -lt 86400 ]; then echo "$(lang de:"vor" en:"") $((s / 3600)) h$(lang de:"" en:" ago")"
	else echo "$(lang de:"vor" en:"") $((s / 86400)) $(lang de:"Tagen" en:"days ago")"
	fi
}
esc() { sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g'; }
running() {
	local pid=$(cat /var/run/phoneblock/$1.pid 2>/dev/null)
	[ -n "$pid" ] && kill -0 "$pid" 2>/dev/null \
		&& echo "$(lang de:"l&auml;uft" en:"running")" \
		|| echo "<b>$(lang de:"l&auml;uft nicht" en:"not running")</b>"
}

sec_begin "Status"
if [ -n "$status" ]; then
	version=$(echo "$status" | sed -n 's/.*"firmware_version":"\([^"]*\)".*/\1/p' | tr -cd 'A-Za-z0-9.-')
	registered=$(echo "$status" | sed -n 's/.*"sip":{[^}]*"registered":\(true\|false\).*/\1/p')
	token=$(echo "$status" | sed -n 's/.*"token_ok":\(true\|false\).*/\1/p')
	bl=$(echo "$status" | sed -n 's/.*"blocklist":{\([^}]*\)}.*/\1/p')
	bl_size=$(echo "$bl" | sed -n 's/.*"community_size":\([0-9]*\).*/\1/p')
	bl_ago=$(echo "$bl" | sed -n 's/.*"last_ago_s":\(-\{0,1\}[0-9]*\).*/\1/p')
	bl_ok=$(echo "$bl" | sed -n 's/.*"last_ok":\(true\|false\).*/\1/p')
	bl_err=$(echo "$bl" | sed -n 's/.*"last_error":"\([^"]*\)".*/\1/p' | esc)
	cat << EOF2
<p>$(lang de:"Version" en:"Version"): $version<br>
$(lang de:"An der FRITZ!Box angemeldet" en:"Registered with the FRITZ!Box"): $(yesno "$registered")<br>
$(lang de:"PhoneBlock-Token g&uuml;ltig" en:"PhoneBlock token valid"): $(yesno "$token")<br>
$(lang de:"Sperrliste" en:"Blocklist"): ${bl_size:-0} $(lang de:"Eintr&auml;ge, abgeglichen" en:"entries, synced") $(ago "$bl_ago")$([ "$bl_ok" = false ] && [ -n "$bl_err" ] && echo " &ndash; $bl_err")</p>
EOF2
else
	echo "<p>$(lang de:"PhoneBlock l&auml;uft nicht oder antwortet nicht." en:"PhoneBlock is not running or does not answer.")</p>"
fi
cat << EOF2
<p><small>$(lang de:"Netzwerk-Raum" en:"Network namespace"): $(running ns) &middot;
$(lang de:"Proxy nach drau&szlig;en" en:"Outbound proxy"): $(running tinyproxy) &middot;
$(lang de:"Weiterleitung der Weboberfl&auml;che" en:"Web interface forwarding"): $(running web) &middot;
$(lang de:"Sicherung der Einstellungen" en:"Settings backup"): $(running watch)</small></p>
EOF2
if [ -n "$status" ]; then
	# the last 5 warnings and errors, newest first
	wget -q -T 2 -O - $pb/api/errors 2>/dev/null | sed 's/^{"errors":\[//; s/\]}$//; s/},{/}\n{/g' | tail -n 5 | awk '{ l[NR] = $0 } END { for (i = NR; i > 0; i--) print l[i] }' > /tmp/.phoneblock-errors
	if [ -s /tmp/.phoneblock-errors ]; then
		echo "<p>$(lang de:"Letzte Meldungen" en:"Recent messages"):</p><ul>"
		while read -r line; do
			e_age=$(echo "$line" | sed -n 's/.*"age_s":\([0-9]*\).*/\1/p')
			e_lvl=$(echo "$line" | sed -n 's/.*"level":"\([A-Z]\)".*/\1/p')
			e_tag=$(echo "$line" | sed -n 's/.*"tag":"\([^"]*\)".*/\1/p' | esc)
			e_msg=$(echo "$line" | sed -n 's/.*"message":"\(.*\)"}$/\1/p' | sed 's/\\"/"/g; s/\\\\/\\/g' | esc)
			[ "$e_lvl" = E ] && e_lvl="<b>$(lang de:"Fehler" en:"Error")</b>" || e_lvl="$(lang de:"Warnung" en:"Warning")"
			echo "<li><small>$(ago "$e_age") &middot; $e_lvl &middot; $e_tag: $e_msg</small></li>"
		done < /tmp/.phoneblock-errors
		echo "</ul>"
	else
		echo "<p><small>$(lang de:"Keine Warnungen oder Fehler." en:"No warnings or errors.")</small></p>"
	fi
	rm -f /tmp/.phoneblock-errors
fi
sec_end

sec_begin "$(lang de:"Weboberfl&auml;che" en:"Web interface")"
cat << EOF2
<p><a href="http://$lan_ip:$PHONEBLOCK_WEB_PORT/" target="_blank">$(lang de:"PhoneBlock &ouml;ffnen" en:"Open PhoneBlock")</a></p>
EOF2
cgi_print_textline_p "web_port" "$PHONEBLOCK_WEB_PORT" 5 "$(lang de:"Port auf der LAN-Adresse der Box" en:"Port on the box's LAN address"): "
cat << EOF2
<p>$(lang de:"Zus&auml;tzlich erlaubte Netze" en:"Additionally allowed networks"):<br>
<textarea id="id_web_allow" name="web_allow" rows="4" cols="40" wrap="off">$PHONEBLOCK_WEB_ALLOW</textarea></p>
<p><small>$(lang \
de:"Ohne Eintrag ist die Weboberfl&auml;che nur aus dem LAN-Subnetz der Box erreichbar. Sollen weitere Netze zugreifen d&uuml;rfen, etwa ein VPN oder ein anderes Subnetz im Heimnetz, diese hier in CIDR-Schreibweise eintragen, ein Netz pro Zeile (Beispiel: <code>10.0.0.0/24</code>). Text nach <code>#</code> gilt als Kommentar. Alle anderen Adressen, auch aus dem Gastnetz und dem Internet, werden abgewiesen." \
en:"Without an entry, the web interface is only reachable from the box's LAN subnet. To allow further networks, such as a VPN or another subnet in the home network, enter them here in CIDR notation, one network per line (example: <code>10.0.0.0/24</code>). Text after <code>#</code> is a comment. All other addresses, including guest network and internet, are rejected.")</small></p>
EOF2
sec_end

sec_begin "$(lang de:"Speicher" en:"Storage")"
cgi_print_textline_p "data" "$PHONEBLOCK_DATA" 55/250 "$(lang de:"Ordner f&uuml;r Daten" en:"Data directory"): "
cgi_print_textline_p "rec_cap_mb" "$PHONEBLOCK_REC_CAP_MB" 5 "$(lang de:"Platz f&uuml;r Aufnahmen (MB)" en:"Space for recordings (MB)"): "
cat << EOF2
<p><small>$(lang \
de:"Hier liegen Sperrlisten, Ansagen, Anrufliste und Aufnahmen. Leer bedeutet RAM: Sperrlisten und Ansagen l&auml;dt PhoneBlock nach einem Neustart der Box neu, die eigene Anrufliste von PhoneBlock ist dann aber weg. F&uuml;r dauerhafte Daten einen Ordner auf einem USB-Speicher eintragen, zum Beispiel <code>/var/media/ftp/USB-STICK/phoneblock</code>. Der Ordner braucht mindestens 20 MB plus den Platz f&uuml;r Aufnahmen. Der interne Speicher unter <code>/var/media/ftp</code> ist auf vielen Boxen nur wenige MB gro&szlig; und reicht daf&uuml;r nicht. Ist der Ordner beim Start nicht beschreibbar oder zu klein, nutzt PhoneBlock den RAM. Aufnahmen sind in PhoneBlock standardm&auml;&szlig;ig aus. Ist ihr Platz voll, werden die &auml;ltesten gel&ouml;scht." \
en:"Blocklists, announcements, call list and recordings are kept here. Empty means RAM: PhoneBlock downloads blocklists and announcements again after the box restarts, but its own call list is lost. For persistent data enter a directory on USB storage, for example <code>/var/media/ftp/USB-STICK/phoneblock</code>. The directory needs at least 20 MB plus the space for recordings. The internal storage under <code>/var/media/ftp</code> is only a few MB on many boxes and is not enough. If the directory is not writable or too small at start, PhoneBlock uses RAM. Recordings are off by default in PhoneBlock. When their space is full, the oldest are deleted.")</small></p>
EOF2
sec_end

sec_begin "$(lang de:"Protokoll" en:"Log")"
cat << EOF2
<p><input type="hidden" name="log" value="no"><input id="id_log" type="checkbox" name="log" value="yes"$log_chk>
<label for="id_log">$(lang de:"Ausf&uuml;hrliches Protokoll nach /var/log/phoneblock.log schreiben (nur zur Fehlersuche, liegt im RAM)" en:"Write a detailed log to /var/log/phoneblock.log (for debugging only, kept in RAM)")</label></p>
EOF2
sec_end
