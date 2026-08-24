from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.extensions import db
from app.models.Article import Article
from app.models.Utilisateur import Utilisateur

article_bp = Blueprint('article', __name__)


def _serialize_article(article: Article) -> dict:
    return {
        'id': article.id,
        'nom': article.nom,
        'reference': article.reference,
        'description': article.description,
        'prix_vente_ht': float(article.prix_vente_ht) if article.prix_vente_ht is not None else 0,
        'prix_vente_ttc': float(article.prix_vente_ttc) if article.prix_vente_ttc is not None else 0,
        'est_affiche_ttc': article.est_affiche_ttc,
        'est_service': article.est_service,
        'image': article.image,
        'est_bloque': article.est_bloque,
        'est_supprime': article.est_supprime,
        'tva_id': article.tva_id,
        'famille_article_id': article.famille_article_id,
        'sous_famille_article_id': article.sous_famille_article_id,
        'unite_id': article.unite_id,
        'stock_disponible': float(article.stock_disponible) if article.stock_disponible is not None else 0,
    }


def _require_admin():
    """Returns None if the current user is an admin, otherwise an (response, status) tuple."""
    user_id = get_jwt_identity()
    user = Utilisateur.query.get(user_id) if user_id else None
    if not user or not user.roles or 'ROLE_ADMIN' not in user.roles:
        return jsonify({'error': 'Only administrators can manage products'}), 403
    return None


@article_bp.route('', methods=['GET'])
@jwt_required()
def list_articles():
    only_active = request.args.get('active', 'true').lower() == 'true'
    query = Article.query
    if only_active:
        query = query.filter_by(est_supprime=False, est_bloque=False)
    articles = query.order_by(Article.nom.asc()).all()
    return jsonify([_serialize_article(article) for article in articles]), 200


@article_bp.route('/<int:article_id>', methods=['GET'])
@jwt_required()
def get_article(article_id: int):
    article = Article.query.get_or_404(article_id)
    return jsonify(_serialize_article(article)), 200


@article_bp.route('', methods=['POST'])
@jwt_required()
def create_article():
    denied = _require_admin()
    if denied:
        return denied

    data = request.get_json() or {}
    if not data.get('nom'):
        return jsonify({'error': 'Product name is required'}), 400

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
        sous_famille_article_id=data.get('sous_famille_article_id'),
        unite_id=data.get('unite_id'),
        stock_disponible=data.get('stock_disponible', 0),
        est_bloque=False,
        est_supprime=False
    )
    db.session.add(article)
    db.session.commit()

    return jsonify(_serialize_article(article)), 201


@article_bp.route('/<int:article_id>', methods=['PUT'])
@jwt_required()
def update_article(article_id: int):
    denied = _require_admin()
    if denied:
        return denied

    article = Article.query.get_or_404(article_id)
    data = request.get_json() or {}

    for field in ('nom', 'reference', 'description', 'prix_vente_ht', 'prix_vente_ttc',
                  'est_affiche_ttc', 'est_service', 'image', 'tva_id',
                  'famille_article_id', 'sous_famille_article_id', 'unite_id',
                  'stock_disponible', 'est_bloque'):
        if field in data:
            setattr(article, field, data[field])

    db.session.commit()
    return jsonify(_serialize_article(article)), 200


@article_bp.route('/<int:article_id>', methods=['DELETE'])
@jwt_required()
def delete_article(article_id: int):
    denied = _require_admin()
    if denied:
        return denied

    article = Article.query.get_or_404(article_id)
    article.est_supprime = True  # soft delete
    db.session.commit()
    return jsonify({'message': 'Product deleted'}), 200