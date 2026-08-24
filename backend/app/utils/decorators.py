from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt, jwt_required, get_jwt_identity
from app.models.Utilisateur import Utilisateur


def admin_required(fn):
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        roles = claims.get('roles', [])
        if isinstance(roles, str):
            roles = [roles]
        if 'ROLE_ADMIN' not in roles:
            return jsonify({'error': 'Admin privileges required'}), 403
        return fn(*args, **kwargs)
    return wrapper


def client_owner_or_admin(model, id_kwarg='id'):
    """
    Ensure the authenticated user can only access a resource that belongs
    to their own client account (or is an admin).

    Unlike a naive version that compares the URL's own id to user.client_id
    (which is wrong whenever the resource id isn't itself a client id, e.g.
    an order id or invoice id), this looks up the actual row and checks its
    real client_id foreign key.

    Usage: @client_owner_or_admin(Commande)              # looks for kwargs['id']
           @client_owner_or_admin(Facture, 'facture_id')  # looks for kwargs['facture_id']
    """
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            current_user_id = get_jwt_identity()
            user = Utilisateur.query.get(current_user_id)

            if not user:
                return jsonify({'error': 'User not found'}), 404

            roles = user.roles or []
            if isinstance(roles, str):
                roles = [roles]
            if 'ROLE_ADMIN' in roles:
                kwargs['current_user'] = user
                return fn(*args, **kwargs)

            resource_id = kwargs.get(id_kwarg)
            if resource_id is None:
                return jsonify({'error': 'Resource id missing from request'}), 400

            resource = model.query.get(resource_id)
            if resource is None:
                return jsonify({'error': 'Not found'}), 404

            if resource.client_id != user.client_id:
                return jsonify({'error': 'Access denied for this client'}), 403

            kwargs['current_user'] = user
            return fn(*args, **kwargs)
        return wrapper
    return decorator