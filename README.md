# Mémoire de Master — Tolome Didier AITONDJI

**Institut de Formation et de Recherche en Informatique (IFRI)**  
Université d'Abomey-Calavi — option *Systèmes d'Informations et Réseaux Informatiques*

**Titre :** Développement d'un outil assisté par intelligence artificielle pour la génération automatique de diagrammes TikZ à partir de captures d'écran, appliqué aux schémas de réseaux informatiques

## Template

La classe `ifri.cls` et la structure des fichiers (page de garde, sommaire, liminaires, chapitres, table des matières en fin de document) reprennent le **template IFRI Master** tel qu'il a été accepté lors d'une soutenance récente. Le contenu scientifique est celui de ce mémoire.

## Arborescence

| Fichier | Rôle |
|---------|------|
| `main.tex` | Point d'entrée |
| `ifri.cls` | Classe officielle IFRI |
| `0-dedicace.tex` … `4-conclusion.tex` | Pages liminaires, introduction, conclusion |
| `1-partie/` … `4-partie/` | Chapitres 1 à 4 |
| `sigles.tex` | Liste des acronymes (longtable IFRI) |
| `glossaire_reduit.tex` | Définitions `\gls{...}` dans le texte |
| `biblio.bib` | Bibliographie |
| `annexe.tex` | Annexes |
| `images/` | Logos UAC/IFRI et illustrations |

## Compilation

Fermer le PDF s'il est ouvert, puis depuis la racine du dépôt :

```powershell
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

Ou, si `latexmk` est installé :

```powershell
latexmk -pdf main.tex
```

## Application logicielle

Le prototype se trouve dans **`application/`** (backend FastAPI + frontend React). Voir `application/README.md`.

Démarrage :

```powershell
cd application
.\scripts\start-backend.ps1
# autre terminal
.\scripts\start-frontend.ps1
```
