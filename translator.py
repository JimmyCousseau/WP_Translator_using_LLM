from flask import Flask, request, jsonify
from flask_cors import CORS
from bs4 import BeautifulSoup, NavigableString, Comment
from transformers import MarianMTModel, MarianTokenizer
import torch

app = Flask(__name__)
CORS(app)


class WordPressTranslator:
    def __init__(self):
        self.models = {}
        self.tokenizers = {}
        self.device = self.setup_device()
        self.preload_models()

    def setup_device(self):
        """Configure le device (GPU ou CPU)"""
        if torch.cuda.is_available():
            device = torch.device("cuda")
            print(f"✓ GPU détecté: {torch.cuda.get_device_name(0)}")
        else:
            device = torch.device("cpu")
            print("✓ Utilisation du CPU")
        return device

    def get_model_name(self, source_lang, target_lang):
        """Retourne le nom du modèle Helsinki-NLP"""
        return f"Helsinki-NLP/opus-mt-{source_lang}-{target_lang}"

    def load_model(self, source_lang, target_lang):
        """Charge un modèle de traduction"""
        model_key = f"{source_lang}-{target_lang}"

        if model_key in self.models:
            return self.models[model_key], self.tokenizers[model_key]

        print(f"Chargement du modèle {source_lang} → {target_lang}...")

        model_name = self.get_model_name(source_lang, target_lang)
        tokenizer = MarianTokenizer.from_pretrained(model_name)
        model = MarianMTModel.from_pretrained(model_name)
        model = model.to(self.device)
        model.eval()

        self.models[model_key] = model
        self.tokenizers[model_key] = tokenizer

        print(f"✓ Modèle {source_lang} → {target_lang} chargé")

        return model, tokenizer

    def preload_models(self):
        """Précharge les modèles courants"""
        pairs = [
            ("en", "es"),
            ("en", "fr"),
            ("es", "en"),
            ("es", "fr"),
            ("fr", "en"),
            ("fr", "es"),
        ]

        print("\n" + "=" * 60)
        print("PRÉCHARGEMENT DES MODÈLES")
        print("=" * 60)

        for src, tgt in pairs:
            try:
                self.load_model(src, tgt)
            except Exception as e:
                print(f"⚠️  Impossible de charger {src}→{tgt}: {e}")

        print(f"✓ {len(self.models)} modèles chargés")
        print("=" * 60 + "\n")

    def translate_text(self, text, source_lang, target_lang):
        """Traduit un texte"""
        try:
            model, tokenizer = self.load_model(source_lang, target_lang)

            inputs = tokenizer(
                text, return_tensors="pt", padding=True, truncation=True, max_length=512
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            with torch.no_grad():
                translated = model.generate(**inputs, max_length=512)

            translation = tokenizer.decode(translated[0], skip_special_tokens=True)
            return translation

        except Exception as e:
            print(f"❌ Erreur traduction: {e}")
            return text

    def translate_wordpress_content(self, html, source_lang, target_lang):
        """Traduit le contenu WordPress"""
        SKIP_PARENTS = (
            "script",
            "style",
            "head",
            "code",
            "pre",
        )
        soup = BeautifulSoup(html, "html.parser")
        text_nodes = []

        # Extraire tous les nœuds texte
        for node in soup.descendants:
            if isinstance(node, NavigableString):
                if isinstance(node, Comment):
                    continue
                if node.parent.name in SKIP_PARENTS:
                    continue

                text = str(node).strip()
                if len(text.strip()) < 2:
                    continue
                if text:
                    text_nodes.append(node)

        if not text_nodes:
            return html

        print(f"📝 {len(text_nodes)} textes à traduire")

        # Traduire chaque nœud
        for i, node in enumerate(text_nodes, 1):
            original_text = str(node)
            translated_text = self.translate_text(
                original_text, source_lang, target_lang
            )
            node.replace_with(translated_text)

            if i % 5 == 0 or i == len(text_nodes):
                progress = (i / len(text_nodes)) * 100
                print(f"Progress: {progress:.1f}% ({i}/{len(text_nodes)})")

        print(f"✓ Traduction terminée")
        return str(soup)


# Initialiser le traducteur
print("🚀 Démarrage du traducteur WordPress")
translator = WordPressTranslator()


@app.route("/translate", methods=["POST"])
def translate():
    data = request.json or {}
    content = data.get("content")
    source = data.get("source_lang", "es")
    target = data.get("target_lang", "fr")

    if not content:
        return jsonify({"error": "Contenu manquant"}), 400

    print(f"\n{'='*60}")
    print(f"📄 Nouvelle requête: {source} → {target}")
    print(f"{'='*60}")

    translated = translator.translate_wordpress_content(content, source, target)

    print(f"{'='*60}\n")

    return jsonify({"translated_content": translated})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "models_loaded": len(translator.models)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
