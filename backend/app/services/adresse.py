from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.extensions import db
from app.models.Adresse import Adresse
from app.models.Utilisateur import Utilisateur


adresse_bp = Blueprint('adresse', __name__)


def _serialize_adresse(adresse: Adresse) -> dict:
    return {
        'id': adresse.id,
        'client_id': adresse.client_id,
        'adresse': adresse.adresse,
        'complement': adresse.complement,
        'ville_id': adresse.ville_id,

        # GPS coordinates
        'latitude': float(adresse.latitude) if adresse.latitude is not None else None,
        'longitude': float(adresse.longitude) if adresse.longitude is not None else None,

        'email': adresse.email,
        'societe': adresse.societe,
        'est_default': adresse.est_default,
        'est_livraison': adresse.est_livraison,
        'est_supprime': adresse.est_supprime,

        # Frontend-friendly fields
        'title': adresse.societe,
        'line': adresse.adresse,
        'city': adresse.complement,
        'default': adresse.est_default,
    }


@adresse_bp.route('', methods=['GET'])
@jwt_required()
def list_addresses():
    client_id = request.args.get('client_id', type=int)

    query = Adresse.query.filter_by(est_supprime=False)

    if client_id:
        query = query.filter_by(client_id=client_id)

    addresses = (
        query
        .order_by(
            Adresse.est_default.desc(),
            Adresse.id.asc()
        )
        .all()
    )

    return jsonify([
        _serialize_adresse(adresse)
        for adresse in addresses
    ]), 200


@adresse_bp.route('/mine', methods=['GET'])
@jwt_required()
def list_my_shipping_addresses():
    current_user = Utilisateur.query.get(int(get_jwt_identity()))

    if not current_user or not current_user.client_id:
        return jsonify({
            'error': 'No client account associated with this user'
        }), 400

    addresses = (
        Adresse.query
        .filter_by(
            client_id=current_user.client_id,
            est_supprime=False,
            est_livraison=True
        )
        .order_by(
            Adresse.est_default.desc(),
            Adresse.id.asc()
        )
        .all()
    )

    return jsonify([
        _serialize_adresse(adresse)
        for adresse in addresses
    ]), 200


@adresse_bp.route('', methods=['POST'])
@jwt_required()
def create_address():
    data = request.get_json() or {}

    # Required field
    if not data.get('client_id'):
        return jsonify({
            'error': 'client_id is required'
        }), 400

    adresse = Adresse(
        client_id=data['client_id'],
        adresse=data.get('adresse'),
        complement=data.get('complement'),
        ville_id=data.get('ville_id'),

        # GPS coordinates
        latitude=data.get('latitude'),
        longitude=data.get('longitude'),

        email=data.get('email'),
        societe=data.get('societe'),
        est_default=bool(data.get('est_default', False)),
        est_livraison=bool(data.get('est_livraison', False)),
        est_supprime=False,
    )

    db.session.add(adresse)
    db.session.commit()

    return jsonify(
        _serialize_adresse(adresse)
    ), 201


@adresse_bp.route('/<int:adresse_id>', methods=['PUT', 'PATCH'])
@jwt_required()
def update_address(adresse_id):
    adresse = Adresse.query.get(adresse_id)

    if adresse is None:
        return jsonify({
            'error': 'Address not found'
        }), 404

    data = request.get_json() or {}

    # Update only fields that were actually provided
    if 'client_id' in data:
        adresse.client_id = data['client_id']

    if 'adresse' in data:
        adresse.adresse = data['adresse']

    if 'complement' in data:
        adresse.complement = data['complement']

    if 'ville_id' in data:
        adresse.ville_id = data['ville_id']

    # GPS coordinates
    if 'latitude' in data:
        adresse.latitude = data['latitude']

    if 'longitude' in data:
        adresse.longitude = data['longitude']

    if 'email' in data:
        adresse.email = data['email']

    if 'societe' in data:
        adresse.societe = data['societe']

    if 'est_default' in data:
        adresse.est_default = bool(data['est_default'])

    if 'est_livraison' in data:
        adresse.est_livraison = bool(data['est_livraison'])

    if 'est_supprime' in data:
        adresse.est_supprime = bool(data['est_supprime'])

    db.session.commit()

    return jsonify(
        _serialize_adresse(adresse)
    ), 200


@adresse_bp.route('/<int:adresse_id>', methods=['DELETE'])
@jwt_required()
def delete_address(adresse_id):
    adresse = Adresse.query.get(adresse_id)

    if adresse is None:
        return jsonify({
            'error': 'Address not found'
        }), 404

    # Soft delete
    adresse.est_supprime = True

    db.session.commit()

    return jsonify({
        'message': 'Address deleted successfully'
    }), 200