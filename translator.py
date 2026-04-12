from flask import Flask, request, jsonify
from flask_cors import CORS
from bs4 import BeautifulSoup, NavigableString, Comment
from transformers import MarianMTModel, MarianTokenizer
import torch

app = Flask(__name__)
CORS(app)

# Balises dont le contenu texte ne doit pas être traduit
SKIP_PARENTS = {
    "script", "style", "head", "code", "pre",
    "noscript", "svg", "math", "textarea",
}

# Attributs HTML visibles à traduire
TRANSLATE_ATTRS = ["alt", "title", "placeholder", "aria-label"]


class WordPressTranslator:
    def __init__(self):
        self.models = {}
        self.tokenizers = {}
        self.device = self.setup_device()
        self.preload_models()

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------

    def setup_device(self):
        """Configure le device (GPU ou CPU)."""
        if torch.cuda.is_available():
            device = torch.device("cuda")
            print(f"✓ GPU détecté : {torch.cuda.get_device_name(0)}")
        else:
            device = torch.device("cpu")
            print("✓ Utilisation du CPU")
        return device

    def get_model_name(self, source_lang: str, target_lang: str) -> str:
        """Retourne le nom du modèle Helsinki-NLP."""
        return f"Helsinki-NLP/opus-mt-{source_lang}-{target_lang}"

    def load_model(self, source_lang: str, target_lang: str):
        """Charge (ou récupère depuis le cache) un modèle de traduction."""
        model_key = f"{source_lang}-{target_lang}"
        if model_key in self.models:
            return self.models[model_key], self.tokenizers[model_key]

        print(f"Chargement du modèle {source_lang} → {target_lang}…")
        model_name = self.get_model_name(source_lang, target_lang)
        tokenizer = MarianTokenizer.from_pretrained(model_name)
        model = MarianMTModel.from_pretrained(model_name).to(self.device)
        model.eval()

        self.models[model_key] = model
        self.tokenizers[model_key] = tokenizer
        print(f"✓ Modèle {source_lang} → {target_lang} chargé")
        return model, tokenizer

    def preload_models(self):
        """Précharge les paires de langues courantes."""
        pairs = [
            ("en", "es"), ("en", "fr"),
            ("es", "en"), ("es", "fr"),
            ("fr", "en"), ("fr", "es"),
        ]
        print("\n" + "=" * 60)
        print("PRÉCHARGEMENT DES MODÈLES")
        print("=" * 60)
        for src, tgt in pairs:
            try:
                self.load_model(src, tgt)
            except Exception as e:
                print(f"⚠️  Impossible de charger {src}→{tgt} : {e}")
        print(f"✓ {len(self.models)} modèles chargés")
        print("=" * 60 + "\n")

    # ------------------------------------------------------------------
    # Traduction
    # ------------------------------------------------------------------

    def translate_batch(
        self,
        texts: list[str],
        source_lang: str,
        target_lang: str,
        batch_size: int = 16,
    ) -> list[str]:
        """
        Traduit une liste de textes en une ou plusieurs passes (batching).

        Le batching réduit drastiquement le temps de traitement et préserve
        le contexte grammatical mieux que des appels unitaires.
        """
        if not texts:
            return []

        model, tokenizer = self.load_model(source_lang, target_lang)
        results: list[str] = []

        for start in range(0, len(texts), batch_size):
            chunk = texts[start: start + batch_size]

            # Détecter les textes qui seront tronqués
            for text in chunk:
                token_len = len(tokenizer.encode(text))
                if token_len > 512:
                    print(
                        f"⚠️  Texte tronqué : {token_len} tokens "
                        f"(max 512) — début : {text[:60]!r}"
                    )

            inputs = tokenizer(
                chunk,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=512,
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            with torch.no_grad():
                translated_ids = model.generate(**inputs, max_length=512)

            decoded = [
                tokenizer.decode(ids, skip_special_tokens=True)
                for ids in translated_ids
            ]
            results.extend(decoded)

            progress = min(start + batch_size, len(texts)) / len(texts) * 100
            print(f"  Progression : {progress:.1f}% ({min(start + batch_size, len(texts))}/{len(texts)})")

        return results

    # ------------------------------------------------------------------
    # Traitement du HTML WordPress
    # ------------------------------------------------------------------

    def translate_wordpress_content(
        self, html: str, source_lang: str, target_lang: str
    ) -> str:
        """
        Traduit le contenu HTML d'une page WordPress.

        Corrections appliquées :
        - Utilise NavigableString pour replace_with() afin d'éviter
          l'échappement involontaire des caractères HTML.
        - Traduit en batch (gain de vitesse + meilleur contexte).
        - Traduit aussi les attributs alt/title/placeholder/aria-label.
        - Filtre une liste étendue de balises à ignorer (svg, math, …).
        - Utilise formatter="minimal" lors de la re-sérialisation pour
          limiter les modifications du HTML original.
        """
        soup = BeautifulSoup(html, "html.parser")

        # ── 1. Collecter les nœuds texte ─────────────────────────────
        text_nodes: list[NavigableString] = []
        for node in soup.descendants:
            if not isinstance(node, NavigableString):
                continue
            if isinstance(node, Comment):
                continue
            if node.parent and node.parent.name in SKIP_PARENTS:
                continue
            text = str(node).strip()
            if len(text) < 2:
                continue
            text_nodes.append(node)

        print(f"📝 {len(text_nodes)} nœuds texte à traduire")

        # ── 2. Traduire les nœuds texte en batch ─────────────────────
        if text_nodes:
            raw_texts = [str(n) for n in text_nodes]
            translations = self.translate_batch(raw_texts, source_lang, target_lang)

            for node, translated in zip(text_nodes, translations):
                # FIX CRITIQUE : NavigableString évite l'échappement HTML
                # (sans cela, "<strong>" deviendrait "&lt;strong&gt;")
                node.replace_with(NavigableString(translated))

        # ── 3. Traduire les attributs HTML visibles ───────────────────
        attr_tags: list[tuple] = []   # (tag, attr_name, texte_original)
        for tag in soup.find_all(True):
            for attr in TRANSLATE_ATTRS:
                value = tag.get(attr, "").strip()
                if len(value) >= 2:
                    attr_tags.append((tag, attr, value))

        if attr_tags:
            print(f"🏷️  {len(attr_tags)} attributs HTML à traduire")
            attr_texts = [v for _, _, v in attr_tags]
            attr_translations = self.translate_batch(
                attr_texts, source_lang, target_lang
            )
            for (tag, attr, _), translated in zip(attr_tags, attr_translations):
                tag[attr] = translated

        print("✓ Traduction terminée")

        # FIX : formatter="minimal" limite les modifications du HTML
        # (évite la conversion de <br> en <br/>, etc.)
        return soup.encode(formatter="minimal").decode("utf-8")


# ── Initialisation ────────────────────────────────────────────────────

print("🚀 Démarrage du traducteur WordPress")
translator = WordPressTranslator()


# ── Routes Flask ──────────────────────────────────────────────────────

@app.route("/translate", methods=["POST"])
def translate():
    data = request.json or {}
    content = data.get("content")
    source = data.get("source_lang", "es")
    target = data.get("target_lang", "fr")

    if not content:
        return jsonify({"error": "Contenu manquant"}), 400

    print(f"\n{'='*60}")
    print(f"📄 Nouvelle requête : {source} → {target}")
    print(f"{'='*60}")

    translated = translator.translate_wordpress_content(content, source, target)

    print(f"{'='*60}\n")
    return jsonify({"translated_content": translated})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "models_loaded": len(translator.models)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
