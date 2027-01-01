# Design — Maklada QR (tokens)

Source de vérité visuelle, implémentée dans `.streamlit/config.toml` et
`ui.py`. Réutilisable telle quelle pour une éventuelle refonte React (v2).

Navigation : `st.navigation` + sections (Stock / Entrepôt / Livraisons),
icônes Material Symbols, titres par page (`st.Page`). Composants natifs
d'abord (`st.card`, `st.badge`, `st.segmented_control`, `st.pills`,
`st.menu_button`, `ButtonColumn`, `st.echarts_chart`) ; le CSS résiduel de
`ui.py` ne couvre que ce que le thème ne peut pas exprimer (cibles 44px,
numéraires tabulaires, pastilles/états vides).

## Tokens couleur (light industriel)

| Token | Valeur | Usage |
|---|---|---|
| `--mak-primary` | `#0F4C81` bleu acier | actions primaires, focus, sélection |
| `--mak-primary-dark` | `#0B3A66` | survol, titres de marque |
| `--mak-text` | `#16202A` | texte (contraste ≥ 12:1 sur fond) |
| `--mak-muted` | `#4A5A6A` | texte secondaire (≥ 4.5:1 sur blanc/fond) |
| `--mak-bg` | `#F7F9FB` | fond application |
| `--mak-surface` | `#FFFFFF` | cartes/panneaux |
| sidebar | `#EDF1F5` | second plan neutre froid |
| `--mak-border` | `#C9D4DF` | bordures (une carte = bordure **ou** ombre, jamais les deux) |

Statuts (pastille + libellé, jamais la couleur seule) :
rupture `#8F1D1D` sur `#FDECEC` · stock faible `#6B3E00` sur `#FEF3DF` ·
OK `#14532D` sur `#E5F4EA` · info/expédiée `#0B3A66` sur `#E6EEF7`.

## Typographie & rythme

- Une famille sans (stack système), échelle resserrée (1.125–1.2),
  titre page 1.75rem/700, section 1.25rem/700, corps 1rem.
- Espacements multiples de 4px ; cartes radius 12px, contrôles 8px, pills 999px.
- Chiffres tabulaires (`font-variant-numeric: tabular-nums`) sur métriques et tableaux.
- Cibles tactiles ≥ 44px (scan téléphone en entrepôt).

## Mouvement & états

- Transitions 150–250 ms ease-out sur les états (hover, focus) uniquement ;
  coupées sous `prefers-reduced-motion`. Aucune chorégraphie de chargement.
- Chaque page gère : loading (`st.spinner` borné), vide (état qui explique
  la suite), erreur (problème + récupération), succès (`st.toast`).
- Interdit : dégradés, bordure latérale colorée, cartes imbriquées,
  emoji en guise d'icônes, couleur seule pour un statut.
