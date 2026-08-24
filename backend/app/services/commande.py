import uuid
from datetime import datetime, UTC

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.extensions import db
from app.models.Commande import Commande
from app.models.ArticleCommande import ArticleCommande
from app.models.Article import Article
from app.models.Utilisateur import Utilisateur
from app.models.HistoriqueStatutCommande import HistoriqueStatutCommande
from app.models.Facture import Facture
from app.models.ArticleFacture import ArticleFacture
from app.utils.decorators import client_owner_or_admin

commande_bp = Blueprint('commande', __name__)


@commande_bp.route('', methods=['GET'])
@jwt_required()
def list_commandes():
    client_id = request.args.get('client_id', type=int)
    if not client_id:
        return jsonify({'error': 'client_id parameter is required'}), 400

    current_user = Utilisateur.query.get(int(get_jwt_identity()))
    roles = current_user.roles or []
    if isinstance(roles, str):
        roles = [roles]
    if 'ROLE_ADMIN' not in roles and current_user.client_id != client_id:
        return jsonify({'error': 'Unauthorized access'}), 403

    query = Commande.query.filter_by(client_id=client_id, est_supprime=False)

    if request.args.get('numero'):
        query = query.filter(Commande.numero.ilike(f"%{request.args.get('numero')}%"))

    if request.args.get('date_debut'):
        query = query.filter(Commande.date_commande >= request.args.get('date_debut'))

    if request.args.get('date_fin'):
        query = query.filter(Commande.date_commande <= request.args.get('date_fin'))

    if request.args.get('est_valider') is not None:
        est_valider = request.args.get('est_valider').lower() == 'true'
        query = query.filter(Commande.est_valider == est_valider)

    sort_by = request.args.get('sort_by', 'date_commande')
    sort_order = request.args.get('sort_order', 'desc')
    if sort_order == 'desc':
        query = query.order_by(getattr(Commande, sort_by).desc())
    else:
        query = query.order_by(getattr(Commande, sort_by).asc())

    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'items': [
            {
                'id': c.id,
                'numero': c.numero,
                'date_commande': c.date_commande.isoformat() if c.date_commande else None,
                'total_ht': float(c.total_ht) if c.total_ht else 0,
                'total_ttc': float(c.total_ttc) if c.total_ttc else 0,
                'est_valider': c.est_valider,
                'est_solder': c.est_solder,
                'solde_du': float(c.solde_du) if c.solde_du else 0
            } for c in pagination.items
        ],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page,
        'per_page': per_page
    }), 200


@commande_bp.route('/<int:id>', methods=['GET'])
@client_owner_or_admin(Commande)
def get_commande(id, current_user=None):
    commande = Commande.query.get_or_404(id)

    articles = ArticleCommande.query.filter_by(
        piece_id=id, est_supprime=False
    ).order_by(ArticleCommande.ordre).all()

    return jsonify({
        'id': commande.id,
        'numero': commande.numero,
        'date_commande': commande.date_commande.isoformat() if commande.date_commande else None,
        'date_piece': commande.date_piece.isoformat() if commande.date_piece else None,
        'date_echeance': commande.date_echeance.isoformat() if commande.date_echeance else None,
        'total_ht': float(commande.total_ht) if commande.total_ht else 0,
        'total_tva': float(commande.total_tva) if commande.total_tva else 0,
        'total_ttc': float(commande.total_ttc) if commande.total_ttc else 0,
        'est_valider': commande.est_valider,
        'est_solder': commande.est_solder,
        'solde_du': float(commande.solde_du) if commande.solde_du else 0,
        'client_id': commande.client_id,
        'articles': [
            {
                'id': a.id,
                'nom_article': a.nom_article,
                'reference': a.reference,
                'quantite': float(a.quantite) if a.quantite else 0,
                'prix_ht': float(a.prix_ht) if a.prix_ht else 0,
                'prix_ttc': float(a.prix_ttc) if a.prix_ttc else 0,
                'total_prix_ht': float(a.total_prix_ht) if a.total_prix_ht else 0,
                'total_prix_ttc': float(a.total_prix_ttc) if a.total_prix_ttc else 0,
                'taux_tva': float(a.taux_tva) if a.taux_tva else 0,
                'taux_remise': float(a.taux_remise) if a.taux_remise else 0
            } for a in articles
        ]
    }), 200


@commande_bp.route('/<int:id>/tracking', methods=['GET'])
@client_owner_or_admin(Commande)
def get_commande_tracking(id, current_user=None):
    history = HistoriqueStatutCommande.query.filter_by(
        commande_id=id
    ).order_by(HistoriqueStatutCommande.date_changement.asc()).all()

    return jsonify([
        {
            'id': h.id,
            'ancien_status_id': h.ancien_status_id,
            'nouveau_status_id': h.nouveau_status_id,
            'commentaire': h.commentaire,
            'date_changement': h.date_changement.isoformat() if h.date_changement else None
        } for h in history
    ]), 200


@commande_bp.route('', methods=['POST'])
@jwt_required()
def create_commande():
    current_user = Utilisateur.query.get(int(get_jwt_identity()))

    if not current_user or not current_user.client_id:
        return jsonify({'error': 'No client account associated with this user'}), 400

    data = request.get_json() or {}
    items = data.get('items') or []

    if not items:
        return jsonify({'error': 'Cannot place an order with no items'}), 400

    resolved_lines = []
    insufficient = []

    for item in items:
        article_id = item.get('article_id')
        quantite = item.get('quantite')

        if not article_id or not quantite or quantite <= 0:
            return jsonify({
                'error': 'Each item requires a valid article_id and quantite'
            }), 400

        article = Article.query.get(article_id)

        if not article or article.est_supprime or article.est_bloque:
            return jsonify({
                'error': f'Article {article_id} is not available'
            }), 400

        if not article.est_service:
            available = float(article.stock_disponible or 0)

            if available < quantite:
                insufficient.append({
                    'article_id': article.id,
                    'nom': article.nom,
                    'available': available,
                    'requested': quantite
                })

        resolved_lines.append((article, quantite))

    if insufficient:
        return jsonify({
            'error': 'Insufficient stock for one or more items',
            'items': insufficient
        }), 409

    try:
        now = datetime.now(UTC)

        total_ht = 0
        total_ttc = 0

        # =========================
        # CREATE COMMANDE
        # =========================

        commande = Commande(
            numero=f"CMD-{uuid.uuid4().hex[:8].upper()}",
            date_commande=now,
            date_piece=now,
            est_valider=False,
            est_solder=False,
            montant_regle=0,
            client_id=current_user.client_id,
            cree_par_id=current_user.id
        )

        db.session.add(commande)
        db.session.flush()

        commande_lines = []

        for index, (article, quantite) in enumerate(resolved_lines):
            prix_ht = float(article.prix_vente_ht or 0)
            prix_ttc = float(article.prix_vente_ttc or 0)

            ligne_total_ht = prix_ht * quantite
            ligne_total_ttc = prix_ttc * quantite
            ligne_tva = ligne_total_ttc - ligne_total_ht

            ligne = ArticleCommande(
                piece_id=commande.id,
                article_id=article.id,
                nom_article=article.nom,
                reference=article.reference,
                quantite=quantite,
                prix_ht=prix_ht,
                prix_ttc=prix_ttc,
                total_prix_ht=ligne_total_ht,
                total_prix_ttc=ligne_total_ttc,
                taux_tva=0,
                valeur_tva=prix_ttc - prix_ht,
                total_valeur_tva=ligne_tva,
                est_supprime=False,
                ordre=index
            )

            db.session.add(ligne)
            commande_lines.append((ligne, article, quantite))

            total_ht += ligne_total_ht
            total_ttc += ligne_total_ttc

            # Decrease stock
            if not article.est_service:
                article.stock_disponible = (
                    float(article.stock_disponible or 0) - quantite
                )

        commande.total_ht = total_ht
        commande.total_tva = total_ttc - total_ht
        commande.total_ttc = total_ttc
        commande.solde_du = total_ttc

        db.session.flush()

        # =========================
        # CREATE FACTURE
        # =========================

        facture = Facture(
            numero=f"FAC-{uuid.uuid4().hex[:8].upper()}",
            date_facture=now,
            date_piece=now,
            client_id=current_user.client_id,
            status_id=None,
            cree_par_id=current_user.id,
            total_ht=total_ht,
            total_tva=total_ttc - total_ht,
            total_ttc=total_ttc,
            montant_regle=0,
            solde_du=total_ttc,
            est_valider=False,
            est_solder=False,
            est_supprime=False
        )

        db.session.add(facture)
        db.session.flush()

        # =========================
        # CREATE FACTURE LINES
        # =========================

        for index, (commande_line, article, quantite) in enumerate(commande_lines):
            prix_ht = float(commande_line.prix_ht or 0)
            prix_ttc = float(commande_line.prix_ttc or 0)

            total_ligne_ht = float(commande_line.total_prix_ht or 0)
            total_ligne_ttc = float(commande_line.total_prix_ttc or 0)
            total_ligne_tva = total_ligne_ttc - total_ligne_ht

            facture_line = ArticleFacture(
                piece_id=facture.id,
                article_id=article.id,
                nom_article=article.nom,
                reference=article.reference,
                quantite=quantite,
                prix_ht=prix_ht,
                prix_ttc=prix_ttc,
                total_prix_ht=total_ligne_ht,
                total_prix_ttc=total_ligne_ttc,
                taux_tva=0,
                valeur_tva=prix_ttc - prix_ht,
                total_valeur_tva=total_ligne_tva,
                taux_remise=commande_line.taux_remise,
                valeur_remise=commande_line.valeur_remise,
                ordre=index,
                est_commentaire=False,
                est_sous_total=False,
                est_supprime=False
            )

            db.session.add(facture_line)

        # =========================
        # COMMIT EVERYTHING
        # =========================

        db.session.commit()

    except Exception as e:
        db.session.rollback()

        return jsonify({
            'error': 'Failed to place order',
            'details': str(e)
        }), 500

    return jsonify({
        'id': commande.id,
        'numero': commande.numero,
        'total_ht': float(commande.total_ht),
        'total_tva': float(commande.total_tva),
        'total_ttc': float(commande.total_ttc),
        'client_id': commande.client_id,

        # Invoice information
        'facture_id': facture.id,
        'facture_numero': facture.numero
    }), 201