from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, get_jwt
)
from datetime import datetime, timedelta

from app.extensions import db, token_blocklist
from app.models.Utilisateur import Utilisateur
from app.models.Client import Client
import uuid
from app.services.email_service import send_welcome_email, send_reset_password_email
from app.utils.tokens import generate_reset_token, verify_reset_token

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
@jwt_required()
def register():
    """
    Register a new user account.

    Every non-admin account is associated with a Client account.
    Only ROLE_ADMIN accounts are created without a client.
    """
    claims = get_jwt()
    roles = claims.get('roles', [])

    if 'ROLE_ADMIN' not in roles:
        return jsonify({
            'error': 'Only administrators can create accounts'
        }), 403

    data = request.get_json() or {}

    email = (data.get('email') or '').lower().strip()
    password = data.get('password')
    nom = (data.get('nom') or '').strip()

    if not email or not password:
        return jsonify({
            'error': 'Email and password are required'
        }), 400

    if len(password) < 8:
        return jsonify({
            'error': 'Password must be at least 8 characters'
        }), 400

    if Utilisateur.query.filter_by(email=email).first():
        return jsonify({
            'error': 'Email already registered'
        }), 409

    # ---------------------------------------------------------
    # Normalize roles.
    #
    # Frontend may send either:
    #   "ROLE_CLIENT"
    # or:
    #   ["ROLE_CLIENT"]
    # ---------------------------------------------------------
    requested_roles = data.get('roles', 'ROLE_CLIENT')

    if isinstance(requested_roles, str):
        requested_roles = [requested_roles]

    requested_roles = [
        role.strip()
        for role in requested_roles
        if isinstance(role, str) and role.strip()
    ]

    # If no valid role was supplied, make the account a client.
    if not requested_roles:
        requested_roles = ['ROLE_CLIENT']

    # Admin-created accounts should be clients unless explicitly
    # creating an administrator.
    is_admin = 'ROLE_ADMIN' in requested_roles

    if not is_admin:
        requested_roles = ['ROLE_CLIENT']

    try:
        client = None

        # ---------------------------------------------------------
        # Every non-admin user gets a Client account automatically.
        # ---------------------------------------------------------
        if not is_admin:
            client_code = f"CLI-{uuid.uuid4().hex[:8].upper()}"

            client = Client(
                code=client_code,
                nom=nom or email,
                email=email,
                est_bloquer=False,
                est_pospect=False,
                est_supprime=False
            )

            db.session.add(client)
            db.session.flush()

        # ---------------------------------------------------------
        # Create the user.
        # ---------------------------------------------------------
        user = Utilisateur(
            email=email,
            nom=nom,
            roles=','.join(requested_roles),
            client_id=client.id if client else None,
            status='ACTIF'
        )

        user.set_password(password)

        db.session.add(user)
        db.session.commit()

    except Exception as e:
        db.session.rollback()

        current_app.logger.exception(
            f"Failed to create user {email}: {e}"
        )

        return jsonify({
            'error': 'Failed to create user'
        }), 500

    # ---------------------------------------------------------
    # Send welcome email.
    # ---------------------------------------------------------
    email_sent = True

    try:
        send_welcome_email(
            email=user.email,
            nom=user.nom,
            password=password
        )
    except Exception as e:
        current_app.logger.error(
            f"Failed to send welcome email to {user.email}: {e}"
        )
        email_sent = False

    return jsonify({
        'message': (
            'User registered successfully'
            if email_sent
            else 'User registered, but the welcome email could not be sent.'
        ),
        'user_id': user.id,
        'client_id': user.client_id
    }), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate user and return JWT tokens.
    ---
    tags:
      - Authentication
    responses:
      200:
        description: Login successful
      401:
        description: Invalid credentials
      403:
        description: Account blocked or deleted
    """
    data = request.get_json()
    email = data.get('email', '').lower().strip()
    password = data.get('password')
    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400

    user = Utilisateur.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid credentials'}), 401
    if user.est_bloque:
        return jsonify({'error': 'Account blocked. Contact administrator.'}), 403
    if user.est_supprime:
        return jsonify({'error': 'Account deleted'}), 403

    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={
            'email': user.email,
            'roles': user.roles.split(',') if user.roles else ['ROLE_CLIENT'],
            'client_id': user.client_id
        }
    )
    refresh_token = create_refresh_token(identity=str(user.id))

    user.token = refresh_token
    user.date_token = datetime.utcnow()
    db.session.commit()

    return jsonify({
        'access_token': access_token,
        'refresh_token': refresh_token,
        'token_type': 'Bearer',
        'expires_in': 3600,
        'user': {
            'id': user.id,
            'email': user.email,
            'nom': user.nom,
            'roles': user.roles.split(',') if user.roles else ['ROLE_CLIENT'],
            'client_id': user.client_id
        }
    }), 200


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """
    Refresh access token.
    ---
    tags:
      - Authentication
    security:
      - Bearer: []
    responses:
      200:
        description: New access token
      401:
        description: Invalid refresh token
    """
    current_user_id = get_jwt_identity()
    user = Utilisateur.query.get(int(current_user_id))
    if not user or user.est_bloque or user.est_supprime:
        return jsonify({'error': 'Invalid user'}), 401

    new_token = create_access_token(
        identity=str(user.id),
        additional_claims={
            'email': user.email,
            'roles': user.roles.split(',') if user.roles else ['ROLE_CLIENT'],
            'client_id': user.client_id
        }
    )
    return jsonify({'access_token': new_token}), 200


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """
    Revoke current JWT token.
    ---
    tags:
      - Authentication
    security:
      - Bearer: []
    responses:
      200:
        description: Successfully logged out
    """
    jti = get_jwt()['jti']
    token_blocklist.add(jti)
    return jsonify({'message': 'Successfully logged out'}), 200


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_me():
    """
    Get current authenticated user info.
    ---
    tags:
      - Authentication
    security:
      - Bearer: []
    responses:
      200:
        description: Current user info
    """
    user_id = get_jwt_identity()
    user = Utilisateur.query.get(int(user_id))
    if not user:
        return jsonify({'error': 'User not found'}), 404

    return jsonify({
        'id': user.id,
        'email': user.email,
        'nom': user.nom,
        'roles': user.roles.split(',') if user.roles else ['ROLE_CLIENT'],
        'client_id': user.client_id,
        'status': user.status,
        'date_token': user.date_token.isoformat() if user.date_token else None
    }), 200


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """
    Change current user password.
    ---
    tags:
      - Authentication
    security:
      - Bearer: []
    responses:
      200:
        description: Password updated
      400:
        description: Current password incorrect
    """
    data = request.get_json()
    user_id = get_jwt_identity()
    user = Utilisateur.query.get(int(user_id))
    if not user.check_password(data.get('current_password')):
        return jsonify({'error': 'Current password is incorrect'}), 400
    user.set_password(data.get('new_password'))
    db.session.commit()

    jti = get_jwt()['jti']
    token_blocklist.add(jti)

    return jsonify({'message': 'Password updated successfully'}), 200


@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    """
    Request a password reset email.
    ---
    tags:
      - Authentication
    responses:
      200:
        description: Reset email sent (if the account exists)
      400:
        description: Missing email
    """
    data = request.get_json()
    email = (data.get('email') or '').lower().strip()
    if not email:
        return jsonify({'error': 'Email is required'}), 400

    user = Utilisateur.query.filter_by(email=email).first()

    if user and not user.est_supprime and not user.est_bloque:
        token = generate_reset_token(user.id)
        try:
            send_reset_password_email(email=user.email, nom=user.nom, token=token)
        except Exception as e:
            current_app.logger.error(f"Failed to send reset email to {user.email}: {e}")

    return jsonify({'message': 'If an account exists for this email, a reset link has been sent.'}), 200


@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    """
    Reset password using a valid token.
    ---
    tags:
      - Authentication
    responses:
      200:
        description: Password reset successful
      400:
        description: Invalid or expired token
    """
    data = request.get_json()
    token = data.get('token')
    new_password = data.get('new_password')

    if not token or not new_password:
        return jsonify({'error': 'Token and new password are required'}), 400
    if len(new_password) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400

    user_id = verify_reset_token(token)
    if user_id is None:
        return jsonify({'error': 'Invalid or expired reset link'}), 400

    user = Utilisateur.query.get(user_id)
    if not user or user.est_supprime or user.est_bloque:
        return jsonify({'error': 'Invalid or expired reset link'}), 400

    user.set_password(new_password)
    db.session.commit()

    return jsonify({'message': 'Password reset successfully'}), 200