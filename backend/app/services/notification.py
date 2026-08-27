from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.extensions import db
from app.models.Notification import Notification
from app.models.Utilisateur import Utilisateur


notification_bp = Blueprint('notification', __name__)


def _serialize_notification(notification: Notification) -> dict:
    return {
        'id': notification.id,
        'client_id': notification.client_id,
        'utilisateur_id': notification.utilisateur_id,
        'titre': notification.titre,
        'message': notification.message,
        'type': notification.type,
        'lien': notification.lien,
        'entite_type': notification.entite_type,
        'entite_id': notification.entite_id,
        'est_lu': notification.est_lu,
        'date_creation': (
            notification.date_creation.isoformat()
            if notification.date_creation
            else None
        ),

        # Frontend aliases
        'title': notification.titre,
        'detail': notification.message,
        'time': (
            notification.date_creation.isoformat()
            if notification.date_creation
            else None
        ),
        'read': notification.est_lu,
    }


def _get_current_user():
    """
    Get the authenticated user from the JWT.
    """
    identity = get_jwt_identity()

    if not identity:
        return None

    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        return None

    return Utilisateur.query.get(user_id)


def _notification_filter(current_user):
    """
    Notifications are normally scoped to a client account. Some users
    (e.g. administrators) have no client_id, so for those we fall back
    to scoping by utilisateur_id instead, since Notification rows
    created for admins already carry that field.
    """
    if current_user.client_id:
        return Notification.query.filter_by(
            client_id=current_user.client_id
        )

    return Notification.query.filter_by(
        utilisateur_id=current_user.id
    )


# ============================================================
# LIST NOTIFICATIONS
# ============================================================

@notification_bp.route('', methods=['GET'])
@jwt_required()
def list_notifications():

    current_user = _get_current_user()

    if not current_user:
        return jsonify({
            'error': 'User not found'
        }), 401

    notifications = (
        _notification_filter(current_user)
        .order_by(
            Notification.date_creation.desc()
        )
        .all()
    )

    return jsonify([
        _serialize_notification(notification)
        for notification in notifications
    ]), 200


# ============================================================
# MARK ONE NOTIFICATION AS READ
# ============================================================

@notification_bp.route('/<int:notification_id>/read', methods=['PATCH'])
@jwt_required()
def mark_notification_as_read(notification_id):

    current_user = _get_current_user()

    if not current_user:
        return jsonify({
            'error': 'User not found'
        }), 401

    notification = _notification_filter(current_user).filter_by(
        id=notification_id
    ).first()

    if not notification:
        return jsonify({
            'error': 'Notification not found'
        }), 404

    notification.est_lu = True

    db.session.commit()

    return jsonify(
        _serialize_notification(notification)
    ), 200


# ============================================================
# MARK ALL NOTIFICATIONS AS READ
# ============================================================

@notification_bp.route('/read-all', methods=['PATCH'])
@jwt_required()
def mark_all_notifications_as_read():

    current_user = _get_current_user()

    if not current_user:
        return jsonify({
            'error': 'User not found'
        }), 401

    notifications = _notification_filter(current_user).filter_by(
        est_lu=False
    ).all()

    for notification in notifications:
        notification.est_lu = True

    db.session.commit()

    return jsonify({
        'message': 'All notifications marked as read',
        'updated': len(notifications)
    }), 200