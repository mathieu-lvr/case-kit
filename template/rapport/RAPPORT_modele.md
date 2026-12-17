# [Titre du cas]

*[De quoi parle ce rapport, en une phrase] · Support de présentation du case study, tenu à jour pendant la préparation.*

> ⚡ **En bref.** [La recommandation en 2 phrases. À écrire en dernier.]

> 🎨 **Code couleur des conclusions.** 🟢 gain ou résultat positif · 🔴 perte ou problème constaté · 🟠 neutre, non concluant ou hypothèse

> 📐 **Échelle de référence : tous les chiffres s'y rapportent.** [Période · volumes · périmètre]. 📊 [Dashboard](../template/dashboard/dashboard.html) : le dashboard porte les chiffres, ce document porte le raisonnement.

---

## 1 · Le problème et le cadrage

**Le problème tel qu'il est posé :** [reformulation en une phrase]

| Question | Réponse | Source |
|---|---|---|
| [Qui le subit ?] | [réponse] | jury / hypothèse |

> ⚪ **Périmètre.** Dedans : [ce qu'on traite] · Dehors : [ce qu'on laisse]

---

## 2 · Les étapes suivies

| # | Étape | Pourquoi on la fait | Ce qui en est sorti |
|---|---|---|---|
| 1 | Questions de cadrage | [raison] | [résultat] |

---

## 3 · Les pistes envisagées

| Piste | Intérêt | Coût | Risque | Retenue ? |
|---|---|---|---|---|
| [A] | [intérêt] | [coût] | [risque] | ✅ / ❌ |

---

## 4 · Ce qu'on a fait et ce qu'on a trouvé

*Une sous-section par résultat. Les sous-sections découlent du cas.*

### 4.1 [Titre du résultat]

→ [**Nom de la carte**](../template/dashboard/dashboard.html)

<details markdown="1"><summary>Capture</summary>

![capture](captures/4-1.png)

</details>

[Court texte, **chiffres clés en gras**.]

> 🟢 **[Le résultat, en une phrase en gras.]** [Ce que montrent les chiffres.]
>
> **→ [Ce que ça implique pour la décision.]**

> 🔴 **[Problème constaté.]** [Détail.] **→ [Implication.]**

```mermaid
flowchart LR
    A["🔵 Entrée"] --> B["Traitement"] --> C["🟠 Sortie"]
```

---

## 5 · Recommandations

| # | Recommandation | Gain | Base de calcul | Confiance |
|---|---|---|---|---|
| 1 | **[Action]** | **[gain]** | [d'où vient le chiffre] | forte / moyenne / hypothèse |

> 🟢 **Le message d'ensemble.** [Une ou deux phrases.] **→ [Le premier levier.]**

---

## 6 · Suivi de l'impact

*Pour chaque action proposée : pourquoi on la fait, et comment on saura si elle a marché.*

| Action | Pourquoi | Indicateur d'impact | Valeur de départ | Où et à quel rythme on le suit | Ce qui montrerait que ça ne marche pas |
|---|---|---|---|---|---|
| [action] | [problème réglé] | [indicateur] | [valeur, ou « à relever : comment »] | [dashboard, alerte, revue hebdo…] | [signal d'échec] |

> 🟠 **À instrumenter dès le premier jour.** [Ce qu'il faut commencer à enregistrer pour pouvoir mesurer l'impact plus tard.]

---

## 7 · Les choix

| # | Décision | Qui a décidé | Pourquoi | Alternative écartée | Comment je la justifie en une phrase |
|---|---|---|---|---|---|
| 1 | [décision] | moi / Claude | [raison] | [alternative] | [phrase] |

---

## 8 · Ce qu'on n'a pas fait

### Testé et écarté

> 🟠 **8.1 · [Piste testée].** [Ce qu'on a regardé, le chiffre.] → [pourquoi on l'écarte]

### Pas fait, faute de temps ou hors périmètre

| Pas fait | Pourquoi |
|---|---|
| [élément] | manque de temps / hors périmètre / pas de donnée |

---

## 9 · Hypothèses et limites

| Hypothèse | Si elle est fausse… | Comment la vérifier |
|---|---|---|
| [hypothèse] | [conséquence] | [vérification] |

**Ce que la donnée ne permet pas de dire :**
- [limite]

---

## 10 · Ce qui reste à faire

| Priorité | Action | Pour quoi | Comment on mesurera l'impact |
|---|---|---|---|
| 1 | [action] | [objectif] | [indicateur et valeur de départ] |
