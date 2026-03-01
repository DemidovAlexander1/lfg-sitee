from flask import request
from flask_login import current_user
from flask_socketio import emit, join_room, leave_room
from app import socketio, db
from datetime import datetime


@socketio.on('connect')
def handle_connect():
    if current_user.is_authenticated:
        from app.models import User, Message
        # Обновляем статус пользователя
        user = User.query.get(current_user.id)
        if user:
            user.is_online = True
            user.last_seen = datetime.utcnow()
            db.session.commit()
            # Отправляем статус всем
            emit('user_status', {'user_id': user.id, 'username': user.username, 'online': True}, broadcast=True)

            # Отправляем последние 50 сообщений новому пользователю
            messages = Message.query.order_by(Message.timestamp.desc()).limit(50).all()[::-1]
            for msg in messages:
                emit('new_message', {
                    'user': msg.user.username if msg.user else 'Unknown',
                    'message': msg.content,
                    'timestamp': msg.timestamp.strftime('%H:%M'),
                    'user_id': msg.user_id
                }, room=request.sid)


@socketio.on('disconnect')
def handle_disconnect():
    if current_user.is_authenticated:
        from app.models import User
        user = User.query.get(current_user.id)
        if user:
            user.is_online = False
            user.last_seen = datetime.utcnow()
            db.session.commit()
            emit('user_status', {'user_id': user.id, 'username': user.username, 'online': False}, broadcast=True)


@socketio.on('send_message')
def handle_message(data):
    if current_user.is_authenticated:
        from app.models import Message, User
        user = User.query.get(current_user.id)
        if user:
            msg = Message(content=data['message'], user_id=user.id)
            db.session.add(msg)
            db.session.commit()
            emit('new_message', {
                'user': user.username,
                'message': data['message'],
                'timestamp': msg.timestamp.strftime('%H:%M'),
                'user_id': user.id
            }, broadcast=True)


@socketio.on('typing')
def handle_typing(data):
    if current_user.is_authenticated:
        emit('user_typing', {
            'user_id': current_user.id,
            'username': current_user.username,
            'typing': data['typing']
        }, broadcast=True, include_self=False)