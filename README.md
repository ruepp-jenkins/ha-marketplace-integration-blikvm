# Ruepp BliKVM

[Deutsch](README.de.md)

Home Assistant integration for BliKVM devices running the BliKVM OS web backend
(tested with release 3.1.0). User interface in English and German.

## Features

| What | In Home Assistant |
| --- | --- |
| Screen of the computer | Camera with live stream |
| ATX: power button, force off, reset, power and disk LED | Buttons and binary sensors |
| KVM switch channel | Select |
| ISO images stored on the device: mount, unmount | Select |
| Wake-on-LAN targets saved on the device | One button each |
| Video signal, resolution, temperature, load, storage, token expiry | Sensors |
| Keyboard and mouse | Actions and `Ctrl+Alt+Del` button |

Dashboard cards come from
[Ruepp Dashboards](https://github.com/ruepp-jenkins/ha-marketplace-dashboards)
(version 0.2.0 or newer).

## 1. Create an API token

In the account management of the BliKVM web interface, create an API token with only
the permissions you need. The account needs them itself.

| Permission | Enables |
| --- | --- |
| `kvm.view` (required) | Screen, status, switch and Wake-on-LAN lists |
| `kvm.input` | Keyboard and mouse |
| `host.power` | Power button, Wake-on-LAN |
| `host.power.force` | Force off, reset |
| `media.use` | Mount and unmount images |
| `switch.select` | Switch KVM channels |

`device.configure` is not needed. Controls without permission are not created.

A token expires after at most 365 days (default 90, check the date in the **Token
expires** sensor). Home Assistant then asks for a new one.

## 2. Install

Requires Home Assistant 2026.11 or newer.

1. **Settings → Marketplace → Add from link**, enter
   `ruepp-jenkins/ha-marketplace-integration-blikvm`, install and restart.
2. **Settings → Devices & services → Add integration → Ruepp BliKVM**.
3. Enter the address and the token. Turn certificate verification off only for a
   self-signed certificate in a trusted network.

If permissions of the token change, reload the integration.

## Actions

`ruepp_blikvm.send_text` (layouts `en-US`, `de-DE`; choose the layout of the
controlled computer), `send_keys`, `mouse_click` and `mouse_scroll`.

## Security

- The token stays in Home Assistant; the browser gets the video through Home Assistant.
- **Every Home Assistant user can use these controls and see the screen**, not only
  administrators. Grant the token only what all of them may do.
- Text sent with `send_text` can appear in automation traces. Do not put passwords
  into automations.
- ATX acts on the computer wired to the BliKVM or selected on an ATX KVM switch.
  Check the channel first.

## Troubleshooting

- **Clicks fail:** open the HID status in the BliKVM web interface. Clicking at a
  position needs a working absolute mouse; check the USB connection and mouse mode.
- **Mounting fails:** check **Virtual Media** in the BliKVM web interface. The
  message of the device is shown in Home Assistant.

This is an independent project and not affiliated with the maker of BliKVM. ATX uses
the endpoint of the BliKVM web interface, which its OpenAPI document marks as
unsupported; a firmware update could change it.

## Development

```bash
docker build --target check .   # hassfest, lint, validation, tests
```

## License

[MIT](LICENSE)
