# KTP Grenades

Grenade-related plugins for Day of Defeat servers running KTPAMXX.

---

## Plugins

| Plugin | Version | Description |
|--------|---------|-------------|
| **KTPGrenadeLoadout** | 1.0.15 | Per-class grenade loadout configuration via INI file |
| **KTPGrenadeDamage** | 1.0.6 | Grenade damage reduction by configurable percentage |

---

## Requirements

- **KTPAMXX 2.7.29+** with DODX module containing:
  - `dodx_set_grenade_ammo()` / `dodx_get_grenade_ammo()`
  - `dodx_give_grenade()`
  - `dod_damage_pre` forward (Damage plugin)
  - `dod_client_spawn` forward (Loadout plugin — its entire entry point)
  - `dodx_get_grenade_ammo_index()` (Loadout 1.0.14+, DODX 2.7.32) — the
    grenade's ammo slot, used to recognise a throw in the DLL's own `AmmoX`.
    The plugin does not load without it.

  **2.7.29 is the Loadout floor since 1.0.12, and it does not fail loudly.**
  Older DODX writes `m_rgAmmoLast` alongside `m_rgAmmo`, which suppresses the
  game DLL's own `AmmoX`; 1.0.12 dropped the manual `dodx_send_ammox()` that used
  to paper over that. On an older module the plugin still loads, but behaviour is
  **undefined, not merely degraded**: 2.7.27 also addresses `m_rgAmmo` one int
  low (base 289 + adjust 4 = slot 8, not 9), so its ammo writes miss the right
  slot with or without this change. **Ship the module first.**
- **`ktp_version_reporter.inc`** from the KTPAMXX include tree. Both plugins include it,
  so the floor above is understated: any include tree without that file fails to
  compile. Exact minimum release unconfirmed.

Both plugins report name/version/build SHA/build time through the fleet-wide
`amx_ktp_versions` rcon command (ADMIN_RCON).

---

## KTPGrenadeLoadout

Customize grenade counts per class via INI configuration file.

### Features

- **INI-based configuration** - Simple config file format
- **Per-class customization** - Different counts for each DoD class
- **All factions supported** - US, German, and British classes
- **Classes without grenades** - Give grenades to snipers, MGs, etc.
- **Spawn-time application** - Grenades set 0.5 s after each player's own spawn (1.0.15; before, every spawn queued behind the first was processed when the first one's delay ran out). A grenade of the player's own type thrown inside that delay is subtracted, so a class cut from 2 to 1 gets one throw, not two. A throw is the `AmmoX` decrease of the player's grenade slot while he has a grenade drawn; a grenade from a previous life that detonates after the respawn is not counted (1.0.13 counted detonations, which did exactly that)
- **HUD sync** - Client ammo display updates correctly

### Installation

1. Copy `KTPGrenadeLoadout.amxx` to `addons/ktpamx/plugins/`
2. Add to `plugins.ini`: `KTPGrenadeLoadout.amxx`
3. Copy the shipped sample `data/grenade_loadout.ini` to
   `addons/ktpamx/configs/grenade_loadout.ini` and edit it. The block below is an
   illustrative example, not the shipped defaults — the two differ:

```ini
[allies]
garand = 2
carbine = 2
thompson = 1
grease = 1
sniper = 1        ; Classes without default grenades supported
bar = 1
30cal = 1
bazooka = 0

[axis]
kar = 2
k43 = 2
mp40 = 1
mp44 = 1
scharfschutze = 1
fg42 = 1
scopedfg42 = 1
mg34 = 1
mg42 = 1
panzerjager = 0

[british]
enfield = 2
sten = 1
marksman = 1
bren = 1
piat = 0
```

Values must be integers (inline `;`/`#`/`//` comments allowed). Numeric values outside `-1` to `10` are **clamped** to that range silently; non-numeric values are **rejected** with a log line and the class keeps the game default — they no longer silently parse to 0 and strip grenades.

Sections are cosmetic. The parser skips every `[...]` line and matches class names globally, so a key resolves the same regardless of which section it sits under — and a class listed twice anywhere in the file is last-wins.

### CVARs

| CVAR | Default | Description |
|------|---------|-------------|
| `ktp_grenade_loadout` | 1 | Enable/disable plugin (0 = disabled) |
| `ktp_grenade_loadout_debug` | 0 | Verbose per-spawn logging. Leave off in production — this is disk I/O on the game thread (see the 1.0.5 spawn-spike note) |

### Changelog

See [CHANGELOG_Loadout.md](CHANGELOG_Loadout.md)

---

## KTPGrenadeDamage

Reduces grenade damage by a configurable percentage.

### Features

- **Configurable reduction** - Set damage reduction percentage (0-100%). It softens survivable hits; it never prevents a kill (see How It Works)
- **All grenade types** - Hand grenades, stick grenades, Mills bombs
- **Non-intrusive** - Uses DODX damage forward, no entity modification

### Installation

1. Copy `KTPGrenadeDamage.amxx` to `addons/ktpamx/plugins/`
2. Add to `plugins.ini`: `KTPGrenadeDamage.amxx`

### CVARs

| CVAR | Default | Description |
|------|---------|-------------|
| `ktp_grenade_dmg` | 1 | Enable/disable damage reduction (0 = disabled) |
| `ktp_grenade_dmg_reduce` | 50 | Reduction percentage (0-100). 50 = 50% less damage. Cached, and re-cached by a cvar-change hook (1.0.6+), so an rcon change takes effect at once while the damage path still reads no cvar. (`ktp_grenade_dmg` is read live.) |

### How It Works

1. The game applies the full grenade damage first. DODX fires `dod_damage_pre` afterwards, from its Health message handler
2. Plugin checks if weapon is a grenade type
3. Returns modified damage: `original * (100 - reduction) / 100`
4. DODX heals the victim back by the difference, but only if the victim is still alive

**The reduction is a heal-back, so it softens survivable hits and never prevents a kill.** At 50%, a victim on 100 health hit for 100 dies, exactly as without the plugin; hit for 99 he drops to 1 and is healed to 51. At 100% reduction a grenade still kills anyone it would have killed, and every hit it does not kill is healed back in full. Stats book the hit at the reduced value even when the full value killed.

**Whose damage is reduced:**
- An enemy's grenade: reduced.
- The player's **own** grenade: reduced, like an enemy's. DODX sets the team-attack flag only when attacker and victim are different players, so self-damage does not count as friendly fire.
- A teammate's grenade (friendly fire): not reduced, full damage.

**When it does not apply:** DODX skips the forward entirely while its stats are paused (`dodx_set_stats_paused` or `dodstats_pause`). KTPMatchHandler pauses stats while waiting for a half to go live, during round freezes, and after `.testmatch` ends until the next match start or map load, so grenades do full damage in those windows even with `ktp_grenade_dmg 1`. A grenade whose thrower has left the server is not attributed to a grenade and also does full damage.

**Platform contract:** `dod_damage_pre` is an ET_CONTINUE forward — DODX applies the *highest* return value across plugins. If a second damage-modifier plugin ever ships, the least reduction silently wins. The single-modifier assumption is load-bearing.

### Changelog

See [CHANGELOG_Damage.md](CHANGELOG_Damage.md)

---

## Class Names Reference

| Allies | Axis | British |
|--------|------|---------|
| garand | kar | enfield |
| carbine | k43 | sten |
| thompson | mp40 | marksman |
| grease | mp44 | bren |
| sniper | scharfschutze | piat |
| bar | fg42 | |
| 30cal | scopedfg42 | |
| bazooka | mg34 | |
| | mg42 | |
| | panzerjager | |

---

## Compiling

This repo is the stack's one exception to the standard `compile.sh` pattern: it holds
two independently-versioned plugins, so each has its own build script. There is no
`compile.sh` here.

### Loadout Plugin
```bash
wsl bash -c "cd '/mnt/n/Nein_/KTP Git Projects/KTPGrenades' && bash compile_loadout.sh"
```

### Damage Plugin
```bash
wsl bash -c "cd '/mnt/n/Nein_/KTP Git Projects/KTPGrenades' && bash compile_damage.sh"
```

---

## License

GPL-3.0 — see [LICENSE](LICENSE).

---

## Author

**Nein_**
- GitHub: [@afraznein](https://github.com/afraznein)
- Project: KTP Competitive Infrastructure

---

## Related Projects

- [KTPAMXX](https://github.com/afraznein/KTPAMXX) - Custom AMX Mod X with DODX grenade natives
- [KTPMatchHandler](https://github.com/afraznein/KTPMatchHandler) - Competitive match management
- [KTPPracticeMode](https://github.com/afraznein/KTPPracticeMode) - Practice mode with infinite grenades
