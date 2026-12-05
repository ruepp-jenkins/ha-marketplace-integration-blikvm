# Ruepp BliKVM

[English](README.md)

Home-Assistant-Integration für BliKVM-Geräte mit dem Web-Backend von BliKVM OS
(getestet mit Release 3.1.0). Oberfläche auf Englisch und Deutsch.

## Funktionen

| Was | In Home Assistant |
| --- | --- |
| Bildschirm des Computers | Kamera mit Live-Stream |
| ATX: Einschalttaste, hartes Ausschalten, Reset, Power- und Festplatten-LED | Tasten und Binärsensoren |
| Kanal des KVM-Switches | Auswahl |
| Auf dem Gerät gespeicherte ISO-Abbilder einbinden und auswerfen | Auswahl |
| Auf dem Gerät gespeicherte Wake-on-LAN-Ziele | Je eine Taste |
| Videosignal, Auflösung, Temperatur, Last, Speicher, Token-Ablauf | Sensoren |
| Tastatur und Maus | Aktionen und Taste `Strg+Alt+Entf` |

Die Dashboard-Karten kommen aus
[Ruepp Dashboards](https://github.com/ruepp-jenkins/ha-marketplace-dashboards)
(ab Version 0.2.0).

## 1. API-Token anlegen

Lege in der Kontoverwaltung der BliKVM-Weboberfläche ein API-Token an, nur mit den
benötigten Rechten. Das Konto muss diese Rechte selbst besitzen.

| Recht | Ermöglicht |
| --- | --- |
| `kvm.view` (erforderlich) | Bildschirm, Status, Switch- und Wake-on-LAN-Listen |
| `kvm.input` | Tastatur und Maus |
| `host.power` | Einschalttaste, Wake-on-LAN |
| `host.power.force` | Hartes Ausschalten, Reset |
| `media.use` | Abbilder einbinden und auswerfen |
| `switch.select` | KVM-Kanäle umschalten |

`device.configure` ist nicht nötig. Bedienelemente ohne Recht werden nicht angelegt.

Ein Token läuft nach höchstens 365 Tagen ab (Standard 90, das Datum steht im Sensor
**Token läuft ab**). Home Assistant fragt dann nach einem neuen.

## 2. Installieren

Benötigt Home Assistant 2026.11 oder neuer.

1. **Einstellungen → Marketplace → Aus Link hinzufügen**,
   `ruepp-jenkins/ha-marketplace-integration-blikvm` eingeben, installieren, neu starten.
2. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Ruepp BliKVM**.
3. Adresse und Token eingeben. Die Zertifikatsprüfung nur bei einem selbstsignierten
   Zertifikat in einem vertrauenswürdigen Netz abschalten.

Ändern sich die Rechte des Tokens, lade die Integration neu.

## Aktionen

`ruepp_blikvm.send_text` (Layouts `en-US`, `de-DE`; wähle das Layout des gesteuerten
Computers), `send_keys`, `mouse_click` und `mouse_scroll`.

## Sicherheit

- Das Token bleibt in Home Assistant; der Browser erhält das Video über Home Assistant.
- **Jeder Home-Assistant-Benutzer kann diese Bedienelemente nutzen und den Bildschirm
  sehen**, nicht nur Administratoren. Gib dem Token nur, was alle dürfen.
- Mit `send_text` gesendeter Text kann in Automations-Traces erscheinen. Keine
  Passwörter in Automationen.
- ATX wirkt auf den am BliKVM verkabelten bzw. am ATX-KVM-Switch gewählten Computer.
  Prüfe vorher den Kanal.

## Fehlersuche

- **Klicks schlagen fehl:** Prüfe den HID-Status in der BliKVM-Weboberfläche. Klicken
  an eine Position braucht eine funktionierende absolute Maus; prüfe USB-Verbindung
  und Mausmodus.
- **Einbinden schlägt fehl:** Prüfe **Virtual Media** in der BliKVM-Weboberfläche. Die
  Meldung des Geräts wird in Home Assistant angezeigt.

Dies ist ein unabhängiges Projekt ohne Verbindung zum Hersteller von BliKVM. ATX nutzt
den Endpunkt der BliKVM-Weboberfläche, den deren OpenAPI-Dokument als nicht unterstützt
führt; ein Firmware-Update könnte ihn ändern.

## Lizenz

[MIT](LICENSE)
