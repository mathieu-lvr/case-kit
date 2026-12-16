# Contexte : moi, mes préférences, Kleep

*Les faits utiles pour travailler avec moi pendant le case study. Ce sont des informations et des préférences, pas une façon imposée de résoudre le cas.*

---

## 1 · Qui je suis

- **Analytics engineer qui automatise des process avec l'IA.** Diplômé de Télécom Paris (science des données), master en économie du numérique.
- **Environ 3 ans dans une startup e-commerce** (place de marché connectée au stock de centaines de retailers), de data analyst à analytics engineer. Avant : stage data chez un e-commerçant mode, data analyst au ministère de la Santé.
- **Ce que je fais bien :**
  - comprendre un process avec les équipes qui le vivent, jusqu'à ce que chaque action produit en base ;
  - en tirer un modèle de données simple ;
  - livrer un outil que plusieurs équipes adoptent (ops, finance, tech, account management).
- **Exemples concrets :**
  - coût opérationnel par partenaire, réutilisé pour facturer des freelances ;
  - alertes Slack par scénario ;
  - un analyste IA branché sur une couche sémantique ;
  - l'extraction de numéros de suivi colis par LLM.

---

## 2 · Mon architecture data et mes conventions dbt

*Comment j'organise une plateforme data. C'est mon cadre habituel : à reprendre si le cas s'y prête, à simplifier en local (DuckDB à la place de l'entrepôt).*

```mermaid
flowchart LR
    subgraph SRC["🔵 Sources"]
        DB[("Base applicative")]
        API["API / fichiers / Sheets"]
    end
    subgraph ING["Ingestion"]
        EL["Outil d'ingestion<br>ou réplication CDC"]
    end
    subgraph WH["Entrepôt"]
        RAW[("Données brutes")]
        subgraph DBT["dbt"]
            STG["staging · vues"] --> INT["intermediate · vues"] --> MART["marts · tables"]
            MART --> SEM["couche sémantique"]
        end
    end
    subgraph OUT["🟠 Consommation"]
        BI["Metabase / Grafana"]
        AUTO["n8n · alertes Slack"]
        AI["Claude via MCP"]
        APP["Backends métier"]
    end
    DB --> EL
    API --> EL
    EL --> RAW --> STG
    MART --> BI
    MART --> AUTO
    MART --> APP
    SEM --> AI
```

### Les trois couches

| Couche | Matérialisation | Rôle | Nommage |
|---|---|---|---|
| **staging** | vue | Nettoyage 1 pour 1 des sources : typage, renommage. **Aucune jointure, aucune logique métier** | `stg_<source>` |
| **intermediate** | vue | Jointures et logique métier, rangées en sous-dossiers par domaine | `int_<sujet>_<transformation>` |
| **marts** | table | Sorties finales lues par les outils : dimensions, faits, monitoring, vues pour un backend | `fct_<événements>`, `dim_<entité>` |

### Le reste de mes conventions

- **Tags de planification** au lieu d'orchestrer modèle par modèle : `hourly_run`, `daily_run` (la cadence par défaut des marts), `weekly_run`, `manual_run`.
- **Couche sémantique** au-dessus des marts : des métriques gouvernées, que les agents IA utilisent avant de retomber sur du SQL brut.
- **Qualité :**
  - tests de schéma sur chaque clé ;
  - **tests singuliers** dans `tests/data_quality/` (intégrité, réconciliations) ;
  - une macro **`guard_sources_populated`** qui bloque le build si une source arrive vide ;
  - Elementary pour un rapport de qualité quotidien.
- **Accès :** un compte de service par outil, des rôles au moindre privilège, et des vues dédiées pour chaque consommateur applicatif.
- **Monitoring :** des marts dédiés (fraîcheur, coûts, cohérence des réplications).
- **Seuils métier** dans les `vars` de `dbt_project.yml`, jamais en dur dans le SQL.

**Déjà installé par `setup.sh` dans `template/` (à utiliser seulement si c'est utile) :**
- **`template/dbt/`** : un projet dbt-duckdb qui suit ces conventions, sur des données d'exemple (imports de catalogues de marques). On peut le réécrire entièrement.
- **`template/dashboard/`** : `dashboard.sql` → `build_html.py` produit une page HTML à mes couleurs. Une carte s'écrit `-- 1.1 Titre [scalar | bar | line | table]` suivi de sa requête.
- **`template/metabase/`** : `metabase_up.sh` démarre Metabase si la machine le permet, `metabase_dashboard.py` crée le même dashboard sans clic.

---

## 2 bis · Mes règles de rigueur

*Comment je vérifie ce que j'avance. Elles ne disent pas comment résoudre le cas : elles s'appliquent à chaque chiffre et à chaque conclusion.*

| # | Règle | En pratique |
|---|---|---|
| 1 | 🔁 **Un chiffre important se vérifie par un deuxième chemin** | Recalculer autrement (autre table, autre méthode) avant de bâtir dessus |
| 2 | 🥊 **Contester chaque résultat** | Chercher l'explication plus simple, un effet de mélange (le résultat vient de la composition des groupes), un biais de sélection |
| 3 | ⚖️ **Test de cohérence** | Le total colle-t-il avec ce qui est physiquement possible (heures disponibles, volumes, effectifs) ? |
| 4 | 🎯 **Un niveau de confiance par conclusion** | Établie · probable · hypothèse, dit explicitement |
| 5 | 🔗 **Séparer corrélation et causalité** | Une causalité se défend par un contrôle (avant / après, témoin, à caractéristiques égales) |
| 6 | 🚧 **Dire ce que la donnée ne permet pas de conclure** | Et ce qu'il faudrait mesurer pour lever le doute |
| 7 | 🚫 **Jamais de chiffre inventé présenté comme un fait** | Toute supposition est marquée **hypothèse** |

---

## 3 · Mes guidelines de documentation

*À appliquer à tout ce qui est écrit pour être lu : rapport, support, documentation.*

| # | Règle | Exemple |
|---|---|---|
| 1 | **Phrase d'introduction en italique** qui dit de quoi parle la page et à qui elle s'adresse | *Procédure de déploiement de l'app : les étapes pour la mise en production. Destinée aux développeurs de l'équipe.* |
| 2 | **Titres colorés.** Grands titres (H1/H2) : **fond coloré sur toute la ligne**, violet ou marron. Petits titres (H3) : fond coloré ou texte coloré. **Bleu = entrée, orange = sortie** | Grand titre sur fond violet, sous-titre en texte violet ; un callout bleu pour l'entrée, un orange pour la sortie |
| 3 | **Un maximum de code et d'illustrations** : blocs de code, schémas Mermaid, captures | Un bloc de code puis un schéma pour la même idée |
| 4 | **Pleine largeur** : la page en *Full width*, tableaux et schémas sur toute la largeur | Tableau entrée/sortie avec les cellules en `blue_bg` / `orange_bg` |
| 5 | **Emojis et schémas plutôt que du texte long** | Un flowchart `📍 Départ → 🩺 Étape → 🏁 Fin` au lieu d'un paragraphe |
| 6 | **Réponse d'abord** : la réponse en quelques mots, puis le détail | Callout vert « **En bref** — Oui, c'est faisable. », puis l'explication |

**Palette** (couleurs Notion, pour le HTML et les schémas) :

| Rôle | Texte | Fond |
|---|---|---|
| Violet | `#9065B0` | `#F4F0F7` |
| Marron | `#9F6B53` | `#F4EEEE` |
| Bleu (entrée) | `#337EA9` | `#E7F3F8` |
| Orange (sortie) | `#D9730D` | `#FBECDD` |
| Vert (OK, gain) | `#448361` | `#EDF3EC` |
| Rouge (perte) | `#D44C47` | `#FDEBEC` |
| Texte / gris | `#37352F` / `#787774` | page `#FBFBFA` |

---

## 4 · Le rapport : mise en forme

*Le format de mes rapports d'analyse. Les sections propres au cas en découlent ; la mise en forme est fixe. Modèle : `template/rapport/RAPPORT_modele.md`.*

**En tête, trois callouts :**
- **⚡ En bref** : la recommandation en 2 phrases, écrite en dernier.
- **🎨 Code couleur des conclusions :** 🟢 gain ou résultat positif · 🔴 perte ou problème constaté · 🟠 neutre, non concluant ou hypothèse.
- **📐 Échelle de référence :** le périmètre et les volumes auxquels tous les chiffres se rapportent, et le lien vers le dashboard. Le dashboard porte les chiffres, le document porte le raisonnement.

**Les sections** sont numérotées `1 · Titre`, sur fond violet ou marron en alternance, et séparées par `---`.

**Chaque résultat** a la même forme :
- un lien `→ [Nom de la carte](lien)` vers le chiffre détaillé ;
- la capture dans un bloc repliable (`<details markdown="1"><summary>Capture</summary> … </details>`) ;
- un court texte avec **les chiffres clés en gras** ;
- **un callout par conclusion** : la conclusion en une phrase en gras, le détail, puis **`→ ce que ça implique`**.

**En fin de rapport :**
- un tableau **Recommandations** : `# · Recommandation · Gain · Base de calcul · Confiance` ;
- **Ce que j'ai testé et écarté**, un callout 🟠 par piste ;
- **Ce que la donnée ne permet pas de dire**, en liste courte.

**Écriture d'un callout dans `RAPPORT.md`** : une citation qui commence par l'emoji. La couleur suit l'emoji (🟢 vert, 🔴 rouge, 🟠 orange, 🔵 bleu, ⚡ vert, sinon gris).

```markdown
> 🟢 **Trois contrôles ciblés suffisent à attraper 90 % des incidents.** Détail chiffré.
>
> **→ On commence par eux, pas par un moteur générique.**
```

---

## 5 · Kleep (sources publiques)

| Sujet | Ce qu'on sait |
|---|---|
| **Produit** | IA pour l'e-commerce mode : recommandation de taille (le cœur historique, à partir des mesures de chaque vêtement), essayage virtuel, recherche conversationnelle et visuelle, recommandations, merchandising |
| **Clients** | Plus de 150 marques, dont Lacoste, Givenchy, Victoria Beckham, ba&sh, The Kooples, Etam |
| **Résultats publiés** | ba&sh : +88 % d'ajouts au panier en A/B test ; Lacoste : −12 % de retours liés à la taille |
| **Entreprise** | Fondée en 2021, rentable, environ 1,2 M€ d'ARR, Paris et New York, petite équipe senior |
| **Stack** | Python, Node.js, TypeScript / React, AWS |

**Le poste AI Ops (offre publiée).** Premier AI Ops, rattaché aux fondateurs. Il construit des outils internes et des process ; les développeurs gardent le code de production, le Product décide de ce qui est construit.

Les 6 chantiers de l'offre :
1. le process d'**onboarding client**, et repérer les **imports de données clients qui échouent** avant le client ;
2. des chiffres fiables sans développeur, à commencer par les **A/B tests** et les **rapports clients** ;
3. le **ciblage commercial** et un **modèle de pricing** tiré des deals passés ;
4. la remontée des **demandes clients** vers le Product ;
5. un **second brain** partagé, utilisé par les équipes et les agents IA ;
6. les **questionnaires sécurité et RGPD**.

**Ordre prévu sur 4 mois :** vue des imports avec alertes → nouvel onboarding et rapports A/B → ciblage et pricing → second brain.
