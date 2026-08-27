import os
import uuid

from flask import Blueprint, jsonify, request, current_app, send_from_directory
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models.Article import Article
from app.models.Utilisateur import Utilisateur


article_bp = Blueprint('article', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}


def _serialize_article(article: Article) -> dict:
    return {
        'id': article.id,
        'nom': article.nom,
        'reference': article.reference,
        'description': article.description,
        'prix_vente_ht': (
            float(article.prix_vente_ht)
            if article.prix_vente_ht is not None
            else 0
        ),
        'prix_vente_ttc': (
            float(article.prix_vente_ttc)
            if article.prix_vente_ttc is not None
            else 0
        ),
        'est_affiche_ttc': article.est_affiche_ttc,
        'est_service': article.est_service,
        'image': article.image,
        'est_bloque': article.est_bloque,
        'est_supprime': article.est_supprime,
        'tva_id': article.tva_id,
        'famille_article_id': article.famille_article_id,
        'sous_famille_article_id': article.sous_famille_article_id,
        'unite_id': article.unite_id,
        'stock_disponible': (
            float(article.stock_disponible)
            if article.stock_disponible is not None
            else 0
        ),
    }


def _require_admin():
    """
    Returns None if the current user is an admin.
    Otherwise returns a (response, status) tuple.
    """
    user_id = get_jwt_identity()
    user = Utilisateur.query.get(user_id) if user_id else None

    if not user or not user.roles or 'ROLE_ADMIN' not in user.roles:
        return jsonify({
            'error': 'Only administrators can manage products'
        }), 403

    return None


def _allowed_file(filename: str) -> bool:
    return (
        '.' in filename
        and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@article_bp.route('', methods=['GET'])
@jwt_required()
def list_articles():
    """
    GET /articles

    Default shop behavior:
        - est_supprime = False
        - est_bloque = False
        - stock_disponible > 0
        - services remain visible even when stock is 0

    Admin can request:
        GET /articles?active=false

    This returns all articles, including blocked, deleted and
    zero-stock articles.
    """

    only_active = request.args.get('active', 'true').lower() == 'true'

    query = Article.query

    if only_active:
        query = query.filter(
            Article.est_supprime.is_(False),
            Article.est_bloque.is_(False),
            db.or_(
                Article.est_service.is_(True),
                Article.stock_disponible > 0
            )
        )

    articles = query.order_by(Article.nom.asc()).all()

    return jsonify([
        _serialize_article(article)
        for article in articles
    ]), 200


@article_bp.route('/<int:article_id>', methods=['GET'])
@jwt_required()
def get_article(article_id: int):
    article = Article.query.get_or_404(article_id)

    return jsonify(
        _serialize_article(article)
    ), 200


@article_bp.route('', methods=['POST'])
@jwt_required()
def create_article():
    denied = _require_admin()

    if denied:
        return denied

    data = request.get_json() or {}

    if not data.get('nom'):
        return jsonify({
            'error': 'Product name is required'
        }), 400

    article = Article(
        nom=data['nom'].strip(),
        reference=data.get('reference'),
        description=data.get('description'),
        prix_vente_ht=data.get('prix_vente_ht', 0),
        prix_vente_ttc=data.get('prix_vente_ttc', 0),
        est_affiche_ttc=data.get('est_affiche_ttc', False),
        est_service=data.get('est_service', False),
        image=data.get('image'),
        tva_id=data.get('tva_id'),
        famille_article_id=data.get('famille_article_id'),
        sous_famille_article_id=data.get(
            'sous_famille_article_id'
        ),
        unite_id=data.get('unite_id'),
        stock_disponible=data.get('stock_disponible', 0),
        est_bloque=False,
        est_supprime=False
    )

    db.session.add(article)
    db.session.commit()

    return jsonify(
        _serialize_article(article)
    ), 201


@article_bp.route('/<int:article_id>', methods=['PUT'])
@jwt_required()
def update_article(article_id: int):
    denied = _require_admin()

    if denied:
        return denied

    article = Article.query.get_or_404(article_id)
    data = request.get_json() or {}

    for field in (
        'nom',
        'reference',
        'description',
        'prix_vente_ht',
        'prix_vente_ttc',
        'est_affiche_ttc',
        'est_service',
        'image',
        'tva_id',
        'famille_article_id',
        'sous_famille_article_id',
        'unite_id',
        'stock_disponible',
        'est_bloque'
    ):
        if field in data:
            setattr(article, field, data[field])

    db.session.commit()

    return jsonify(
        _serialize_article(article)
    ), 200


@article_bp.route('/<int:article_id>', methods=['DELETE'])
@jwt_required()
def delete_article(article_id: int):
    denied = _require_admin()

    if denied:
        return denied

    article = Article.query.get_or_404(article_id)

    # Soft delete.
    # The database record is NOT physically deleted.
    article.est_supprime = True

    db.session.commit()

    return jsonify({
        'message': 'Product removed from shop'
    }), 200


@article_bp.route('/upload-image', methods=['POST'])
@jwt_required()
def upload_image():
    denied = _require_admin()

    if denied:
        return denied

    if 'file' not in request.files:
        return jsonify({
            'error': 'No file provided'
        }), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({
            'error': 'No file selected'
        }), 400

    if not _allowed_file(file.filename):
        return jsonify({
            'error': 'Unsupported file type'
        }), 400

    upload_folder = current_app.config['UPLOAD_FOLDER']

    os.makedirs(
        upload_folder,
        exist_ok=True
    )

    filename = secure_filename(file.filename)

    ext = filename.rsplit(
        '.',
        1
    )[1].lower()

    unique_name = (
        f"{uuid.uuid4().hex}.{ext}"
    )

    file.save(
        os.path.join(
            upload_folder,
            unique_name
        )
    )

    file_url = (
        f"{request.host_url.rstrip('/')}"
        f"/api/v1/articles/uploads/{unique_name}"
    )

    return jsonify({
        'url': file_url
    }), 201


@article_bp.route(
    '/uploads/<path:filename>',
    methods=['GET']
)
def serve_uploaded_image(filename):
    upload_folder = current_app.config['UPLOAD_FOLDER']

    return send_from_directory(
        upload_folder,
        filename
    )