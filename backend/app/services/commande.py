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
from app.models.Notification import Notification
from app.models.Adresse import Adresse
from app.models.BonLivraison import BonLivraison
from app.models.ArticleBonLivraison import ArticleBonLivraison
from app.utils.decorators import client_owner_or_admin


commande_bp = Blueprint('commande', __name__)


# ============================================================
# LIST COMMANDES
# ============================================================

@commande_bp.route('', methods=['GET'])
@jwt_required()
def list_commandes():
    client_id = request.args.get('client_id', type=int)

    current_user = Utilisateur.query.get(
        int(get_jwt_identity())
    )

    if not current_user:
        return jsonify({
            'error': 'User not found'
        }), 404

    roles = current_user.roles or []

    if isinstance(roles, str):
        roles = [roles]

    is_admin = 'ROLE_ADMIN' in roles

    # Regular clients must always scope to their own client_id.
    # Admins may omit client_id to see orders across every client.
    if not client_id and not is_admin:
        return jsonify({
            'error': 'client_id parameter is required'
        }), 400

    if (
        client_id
        and not is_admin
        and current_user.client_id != client_id
    ):
        return jsonify({
            'error': 'Unauthorized access'
        }), 403

    query = Commande.query.filter_by(
        est_supprime=False
    )

    if client_id:
        query = query.filter_by(client_id=client_id)

    if request.args.get('numero'):
        query = query.filter(
            Commande.numero.ilike(
                f"%{request.args.get('numero')}%"
            )
        )

    if request.args.get('date_debut'):
        query = query.filter(
            Commande.date_commande >= request.args.get(
                'date_debut'
            )
        )

    if request.args.get('date_fin'):
        query = query.filter(
            Commande.date_commande <= request.args.get(
                'date_fin'
            )
        )

    if request.args.get('est_valider') is not None:
        est_valider = (
            request.args.get(
                'est_valider'
            ).lower() == 'true'
        )

        query = query.filter(
            Commande.est_valider == est_valider
        )

    sort_by = request.args.get(
        'sort_by',
        'date_commande'
    )

    sort_order = request.args.get(
        'sort_order',
        'desc'
    )

    # Prevent invalid column names from causing an error.
    allowed_sort_fields = {
        'id',
        'numero',
        'date_commande',
        'date_piece',
        'total_ht',
        'total_ttc',
        'est_valider',
        'est_solder',
        'solde_du'
    }

    if sort_by not in allowed_sort_fields:
        sort_by = 'date_commande'

    sort_column = getattr(
        Commande,
        sort_by
    )

    if sort_order == 'desc':
        query = query.order_by(
            sort_column.desc()
        )
    else:
        query = query.order_by(
            sort_column.asc()
        )

    page = request.args.get(
        'page',
        1,
        type=int
    )

    per_page = min(
        request.args.get(
            'per_page',
            20,
            type=int
        ),
        100
    )

    pagination = query.paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    return jsonify({
        'items': [
            {
                'id': c.id,
                'numero': c.numero,
                'date_commande': (
                    c.date_commande.isoformat()
                    if c.date_commande
                    else None
                ),
                'total_ht': (
                    float(c.total_ht)
                    if c.total_ht is not None
                    else 0
                ),
                'total_ttc': (
                    float(c.total_ttc)
                    if c.total_ttc is not None
                    else 0
                ),
                'est_valider': c.est_valider,
                'est_solder': c.est_solder,
                'solde_du': (
                    float(c.solde_du)
                    if c.solde_du is not None
                    else 0
                )
            }
            for c in pagination.items
        ],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page,
        'per_page': per_page
    }), 200


# ============================================================
# GET SINGLE COMMANDE
# ============================================================

@commande_bp.route('/<int:id>', methods=['GET'])
@client_owner_or_admin(Commande)
def get_commande(id, current_user=None):
    commande = Commande.query.get_or_404(id)

    articles = ArticleCommande.query.filter_by(
        piece_id=id,
        est_supprime=False
    ).order_by(
        ArticleCommande.ordre
    ).all()

    return jsonify({
        'id': commande.id,
        'numero': commande.numero,

        'date_commande': (
            commande.date_commande.isoformat()
            if commande.date_commande
            else None
        ),

        'date_piece': (
            commande.date_piece.isoformat()
            if commande.date_piece
            else None
        ),

        'date_echeance': (
            commande.date_echeance.isoformat()
            if commande.date_echeance
            else None
        ),

        'total_ht': (
            float(commande.total_ht)
            if commande.total_ht is not None
            else 0
        ),

        'total_tva': (
            float(commande.total_tva)
            if commande.total_tva is not None
            else 0
        ),

        'total_ttc': (
            float(commande.total_ttc)
            if commande.total_ttc is not None
            else 0
        ),

        'est_valider': commande.est_valider,
        'est_solder': commande.est_solder,

        'solde_du': (
            float(commande.solde_du)
            if commande.solde_du is not None
            else 0
        ),

        'client_id': commande.client_id,

        'adresse': (
            {
                'id': commande.adresse.id,
                'adresse': commande.adresse.adresse,
                'complement': commande.adresse.complement,
                'societe': commande.adresse.societe,
                'latitude': (
                    float(commande.adresse.latitude)
                    if commande.adresse.latitude is not None
                    else None
                ),
                'longitude': (
                    float(commande.adresse.longitude)
                    if commande.adresse.longitude is not None
                    else None
                ),
            }
            if commande.adresse_id and commande.adresse
            else None
        ),

        'articles': [
            {
                'id': a.id,
                'nom_article': a.nom_article,
                'reference': a.reference,

                'quantite': (
                    float(a.quantite)
                    if a.quantite is not None
                    else 0
                ),

                'prix_ht': (
                    float(a.prix_ht)
                    if a.prix_ht is not None
                    else 0
                ),

                'prix_ttc': (
                    float(a.prix_ttc)
                    if a.prix_ttc is not None
                    else 0
                ),

                'total_prix_ht': (
                    float(a.total_prix_ht)
                    if a.total_prix_ht is not None
                    else 0
                ),

                'total_prix_ttc': (
                    float(a.total_prix_ttc)
                    if a.total_prix_ttc is not None
                    else 0
                ),

                'taux_tva': (
                    float(a.taux_tva)
                    if a.taux_tva is not None
                    else 0
                ),

                'taux_remise': (
                    float(a.taux_remise)
                    if a.taux_remise is not None
                    else 0
                )
            }
            for a in articles
        ]
    }), 200


# ============================================================
# COMMANDE TRACKING
# ============================================================

@commande_bp.route('/<int:id>/tracking', methods=['GET'])
@client_owner_or_admin(Commande)
def get_commande_tracking(id, current_user=None):
    history = HistoriqueStatutCommande.query.filter_by(
        commande_id=id
    ).order_by(
        HistoriqueStatutCommande.date_changement.asc()
    ).all()

    return jsonify([
        {
            'id': h.id,
            'ancien_status_id': h.ancien_status_id,
            'nouveau_status_id': h.nouveau_status_id,
            'commentaire': h.commentaire,
            'date_changement': (
                h.date_changement.isoformat()
                if h.date_changement
                else None
            )
        }
        for h in history
    ]), 200


# ============================================================
# CREATE COMMANDE
# ============================================================

@commande_bp.route('', methods=['POST'])
@jwt_required()
def create_commande():

    current_user = Utilisateur.query.get(
        int(get_jwt_identity())
    )

    if not current_user:
        return jsonify({
            'error': 'User not found'
        }), 404

    if not current_user.client_id:
        return jsonify({
            'error': 'No client account associated with this user'
        }), 400

    data = request.get_json() or {}

    items = data.get('items') or []

    if not items:
        return jsonify({
            'error': 'Cannot place an order with no items'
        }), 400

    # ========================================================
    # VALIDATE SHIPPING ADDRESS
    # ========================================================

    adresse_id = data.get('adresse_id')

    if not adresse_id:
        return jsonify({
            'error': 'adresse_id is required'
        }), 400

    adresse = Adresse.query.filter_by(
        id=adresse_id,
        client_id=current_user.client_id,
        est_supprime=False
    ).first()

    if not adresse:
        return jsonify({
            'error': 'Invalid shipping address'
        }), 400

    resolved_lines = []
    insufficient = []

    # ========================================================
    # VALIDATE ARTICLES AND STOCK
    # ========================================================

    for item in items:

        article_id = item.get('article_id')
        quantite = item.get('quantite')

        if (
            not article_id
            or not quantite
            or quantite <= 0
        ):
            return jsonify({
                'error': (
                    'Each item requires a valid '
                    'article_id and quantite'
                )
            }), 400

        article = Article.query.get(
            article_id
        )

        if (
            not article
            or article.est_supprime
            or article.est_bloque
        ):
            return jsonify({
                'error': (
                    f'Article {article_id} '
                    'is not available'
                )
            }), 400

        if not article.est_service:

            available = float(
                article.stock_disponible or 0
            )

            if available < quantite:
                insufficient.append({
                    'article_id': article.id,
                    'nom': article.nom,
                    'available': available,
                    'requested': quantite
                })

        resolved_lines.append(
            (article, quantite)
        )

    # ========================================================
    # STOCK ERROR
    # ========================================================

    if insufficient:
        return jsonify({
            'error': (
                'Insufficient stock for '
                'one or more items'
            ),
            'items': insufficient
        }), 409

    try:

        now = datetime.now(UTC)

        total_ht = 0
        total_ttc = 0

        # ====================================================
        # CREATE COMMANDE
        # ====================================================

        commande = Commande(
            numero=(
                f"CMD-{uuid.uuid4().hex[:8].upper()}"
            ),
            date_commande=now,
            date_piece=now,
            est_valider=False,
            est_solder=False,
            montant_regle=0,
            client_id=current_user.client_id,
            cree_par_id=current_user.id,
            adresse_id=adresse.id
        )

        db.session.add(commande)

        db.session.flush()

        commande_lines = []

        # ====================================================
        # CREATE COMMANDE LINES
        # + DECREASE STOCK
        # ====================================================

        for index, (
            article,
            quantite
        ) in enumerate(resolved_lines):

            prix_ht = float(
                article.prix_vente_ht or 0
            )

            prix_ttc = float(
                article.prix_vente_ttc or 0
            )

            ligne_total_ht = (
                prix_ht * quantite
            )

            ligne_total_ttc = (
                prix_ttc * quantite
            )

            ligne_tva = (
                ligne_total_ttc
                - ligne_total_ht
            )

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
                valeur_tva=(
                    prix_ttc - prix_ht
                ),
                total_valeur_tva=ligne_tva,
                est_supprime=False,
                ordre=index
            )

            db.session.add(ligne)

            commande_lines.append(
                (
                    ligne,
                    article,
                    quantite
                )
            )

            total_ht += ligne_total_ht
            total_ttc += ligne_total_ttc

            # =================================================
            # DECREASE STOCK
            # =================================================

            if not article.est_service:

                current_stock = float(
                    article.stock_disponible or 0
                )

                new_stock = (
                    current_stock - quantite
                )

                # Never allow negative stock.
                new_stock = max(
                    0,
                    new_stock
                )

                article.stock_disponible = (
                    new_stock
                )

                # =================================================
                # AUTOMATIC SHOP VISIBILITY
                # =================================================

                if new_stock <= 0:
                    article.est_bloque = True

        # ====================================================
        # UPDATE COMMANDE TOTALS
        # ====================================================

        commande.total_ht = total_ht

        commande.total_tva = (
            total_ttc - total_ht
        )

        commande.total_ttc = total_ttc

        commande.solde_du = total_ttc

        db.session.flush()

        # ====================================================
        # CREATE FACTURE
        # ====================================================

        facture = Facture(
            numero=(
                f"FAC-{uuid.uuid4().hex[:8].upper()}"
            ),
            date_facture=now,
            date_piece=now,
            client_id=current_user.client_id,
            status_id=None,
            cree_par_id=current_user.id,

            total_ht=total_ht,

            total_tva=(
                total_ttc - total_ht
            ),

            total_ttc=total_ttc,

            montant_regle=0,
            solde_du=total_ttc,

            est_valider=False,
            est_solder=False,
            est_supprime=False
        )

        db.session.add(facture)

        db.session.flush()

        # ====================================================
        # CREATE FACTURE LINES
        # ====================================================

        for index, (
            commande_line,
            article,
            quantite
        ) in enumerate(commande_lines):

            prix_ht = float(
                commande_line.prix_ht or 0
            )

            prix_ttc = float(
                commande_line.prix_ttc or 0
            )

            total_ligne_ht = float(
                commande_line.total_prix_ht or 0
            )

            total_ligne_ttc = float(
                commande_line.total_prix_ttc or 0
            )

            total_ligne_tva = (
                total_ligne_ttc
                - total_ligne_ht
            )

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
                valeur_tva=(
                    prix_ttc - prix_ht
                ),
                total_valeur_tva=total_ligne_tva,
                taux_remise=(
                    commande_line.taux_remise
                ),
                valeur_remise=(
                    commande_line.valeur_remise
                ),
                ordre=index,
                est_commentaire=False,
                est_sous_total=False,
                est_supprime=False
            )

            db.session.add(
                facture_line
            )

        # ====================================================
        # NOTIFICATIONS
        # ====================================================

        # ----------------------------------------------------
        # 1. Notify the customer
        # ----------------------------------------------------

        db.session.add(
            Notification(
                client_id=current_user.client_id,
                utilisateur_id=current_user.id,
                titre='Commande créée',
                message=(
                    f'Votre commande {commande.numero} '
                    'a été créée avec succès.'
                ),
                type='commande',
                lien=f'/orders/{commande.id}',
                entite_type='commande',
                entite_id=commande.id,
                est_lu=False
            )
        )

        # ----------------------------------------------------
        # 2. Notify administrators
        # ----------------------------------------------------

        admins = Utilisateur.query.filter(
            Utilisateur.roles.ilike('%admin%'),
            Utilisateur.est_bloque == False,
            Utilisateur.est_supprime == False
        ).all()

        for admin in admins:

            # Avoid duplicate notification if the current
            # user happens to be an administrator.
            if admin.id == current_user.id:
                continue

            if not admin.client_id:
                continue

            db.session.add(
                Notification(
                    client_id=admin.client_id,
                    utilisateur_id=admin.id,
                    titre='Nouvelle commande',
                    message=(
                        f'Une nouvelle commande '
                        f'{commande.numero} a été créée.'
                    ),
                    type='commande',
                    lien=f'/orders/{commande.id}',
                    entite_type='commande',
                    entite_id=commande.id,
                    est_lu=False
                )
            )

        # ====================================================
        # COMMIT EVERYTHING
        # ====================================================

        db.session.commit()

    except Exception as e:

        db.session.rollback()

        return jsonify({
            'error': 'Failed to place order',
            'details': str(e)
        }), 500

    # ========================================================
    # SUCCESS RESPONSE
    # ========================================================

    return jsonify({
        'id': commande.id,
        'numero': commande.numero,

        'total_ht': float(
            commande.total_ht
        ),

        'total_tva': float(
            commande.total_tva
        ),

        'total_ttc': float(
            commande.total_ttc
        ),

        'client_id': commande.client_id,
        'adresse_id': commande.adresse_id,

        'facture_id': facture.id,
        'facture_numero': facture.numero
    }), 201


# ============================================================
# CONFIRM COMMANDE -> CREATE DELIVERY
# ============================================================

@commande_bp.route('/<int:id>/confirm', methods=['POST'])
@jwt_required()
def confirm_commande(id):

    current_user = Utilisateur.query.get(
        int(get_jwt_identity())
    )

    if not current_user:
        return jsonify({
            'error': 'User not found'
        }), 404

    roles = current_user.roles or []

    if isinstance(roles, str):
        roles = [roles]

    if 'ROLE_ADMIN' not in roles:
        return jsonify({
            'error': 'Only administrators can confirm orders'
        }), 403

    commande = Commande.query.get_or_404(id)

    if commande.est_valider:
        return jsonify({
            'error': 'This order has already been confirmed'
        }), 409

    lignes = ArticleCommande.query.filter_by(
        piece_id=commande.id,
        est_supprime=False
    ).order_by(
        ArticleCommande.ordre
    ).all()

    if not lignes:
        return jsonify({
            'error': 'This order has no items to deliver'
        }), 400

    adresse = commande.adresse

    try:

        now = datetime.now(UTC)

        # ====================================================
        # CREATE BON DE LIVRAISON
        # ====================================================

        bon_livraison = BonLivraison(
            numero=(
                f"BL-{uuid.uuid4().hex[:8].upper()}"
            ),
            date_livraison=now,
            date_piece=now,
            total_ht=commande.total_ht,
            total_tva=commande.total_tva,
            total_ttc=commande.total_ttc,
            est_valider=True,
            est_imprimer=False,
            est_envoyer=False,
            est_desactive=False,
            tier_id=commande.client_id,
            adresse_livraison=(
                adresse.adresse if adresse else None
            ),
            code_postal_livraison=None,
            societe_livraison=(
                adresse.societe if adresse else None
            ),
            transporteur=None,
            numero_suivi=None
        )

        db.session.add(bon_livraison)

        db.session.flush()

        # ====================================================
        # CREATE DELIVERY LINES FROM ORDER LINES
        # ====================================================

        for ligne in lignes:

            db.session.add(
                ArticleBonLivraison(
                    piece_id=bon_livraison.id,
                    article_id=ligne.article_id,
                    nom_article=ligne.nom_article,
                    code_article=ligne.reference,
                    quantite=ligne.quantite,
                    quantite_transferer=ligne.quantite,
                    prix_ht=ligne.prix_ht,
                    prix_ttc=ligne.prix_ttc,
                    total_prix_ht=ligne.total_prix_ht,
                    total_prix_ttc=ligne.total_prix_ttc,
                    taux_tva=ligne.taux_tva,
                    valeur_tva=ligne.valeur_tva,
                    est_sous_total=False,
                    est_desactive=False
                )
            )

        # ====================================================
        # MARK COMMANDE AS CONFIRMED
        # ====================================================

        commande.est_valider = True

        # ====================================================
        # NOTIFY THE CLIENT
        # ====================================================

        db.session.add(
            Notification(
                client_id=commande.client_id,
                utilisateur_id=commande.cree_par_id,
                titre='Commande confirmée',
                message=(
                    f'Votre commande {commande.numero} '
                    'a été confirmée et est en cours '
                    'de livraison.'
                ),
                type='livraison',
                lien=f'/deliveries/{bon_livraison.id}',
                entite_type='bon_livraison',
                entite_id=bon_livraison.id,
                est_lu=False
            )
        )

        db.session.commit()

    except Exception as e:

        db.session.rollback()

        return jsonify({
            'error': 'Failed to confirm order',
            'details': str(e)
        }), 500

    return jsonify({
        'id': commande.id,
        'numero': commande.numero,
        'est_valider': commande.est_valider,
        'bon_livraison_id': bon_livraison.id,
        'bon_livraison_numero': bon_livraison.numero
    }), 200