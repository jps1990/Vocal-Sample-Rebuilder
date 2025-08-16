# Comment Utiliser le Prototype de Collage Audio

Ce document explique comment installer et utiliser le prototype de l'outil de collage audio.

## 1. Installation et Configuration

Ce projet nécessite Python 3.10+. Le processus d'installation se fait en 3 étapes.

### Étape 1 : Créer un environnement virtuel

Il est fortement recommandé d'utiliser un environnement virtuel (`venv`) pour ce projet afin d'isoler les dépendances.
```bash
python3 -m venv venv
source venv/bin/activate
```

### Étape 2 : Installer les dépendances Python

Cette commande unique installe toutes les bibliothèques nécessaires.
```bash
pip install torch torchaudio openai-whisper demucs librosa pydub "imageio[ffmpeg]" --extra-index-url https://download.pytorch.org/whl/cpu
```
*L'installation peut prendre plusieurs minutes.*

### Étape 3 : Rendre `ffmpeg` accessible (Étape Manuelle Requise)

Les bibliothèques audio de ce projet ont besoin d'un programme nommé `ffmpeg` pour fonctionner correctement. L'étape précédente l'a téléchargé via `imageio-ffmpeg`, mais il n'est pas automatiquement accessible par tout le système.

Pour finaliser l'installation, vous devez exécuter la commande suivante **une seule fois**. Elle crée un lien symbolique qui rend `ffmpeg` visible pour tous les scripts du projet.

```bash
# D'abord, trouvez le chemin vers l'exécutable ffmpeg
FFMPEG_EXE=$(python3 -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())")

# Ensuite, créez un dossier bin local s'il n'existe pas
mkdir -p ~/.local/bin

# Enfin, créez le lien symbolique (le drapeau -f force l'écrasement s'il existe déjà)
ln -sf "$FFMPEG_EXE" ~/.local/bin/ffmpeg
```
**Note :** Vous devrez peut-être redémarrer votre session de terminal pour que ce changement soit pris en compte. Vous pouvez vérifier que cela a fonctionné en tapant `ffmpeg -version`.

## 2. Utilisation

Une fois l'installation et la configuration terminées, l'outil est prêt à être utilisé via `main.py`.

### A : Traiter un fichier audio (`process`)

**Usage :**
```bash
python3 main.py process <chemin_vers_votre_fichier_audio>
```

**Exemple :**
```bash
python3 main.py process "chemin/vers/ma_chanson.mp3"
```

### B : Générer une nouvelle phrase (`generate`)

**Usage :**
```bash
python3 main.py generate "<votre_phrase>"
```

**Exemple :**
```bash
python3 main.py generate "bonjour le monde"
```
