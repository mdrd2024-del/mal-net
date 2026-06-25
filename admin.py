from flask import Blueprint, render_template, session, redirect, url_for, flash, request, jsonify, current_app
from datetime import datetime, timedelta
from sqlalchemy import func
from functools import wraps
from Transaction.database import db, User, Transaction, Wallet, PayoutLog, AuditLog, Balance, TransactionStatus

admin_bp = Blueprint('admin', __name__)

# دالة تزيين للمشرف (آمنة الآن)
def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user_id = session.get('user_id')
        # نمنع الجلسات الوهمية ونركز فقط على المستخدم الحقيقي من قاعدة البيانات
        if not user_id:
            flash('غير مصرح لك بدخول هذه الصفحة.', 'danger')
            return redirect(url_for('main.dashboard'))
        
        user = db.session.get(User, user_id)
        if user and user.is_admin:
            return f(*args, **kwargs)
            
        flash('غير مصرح لك بدخول هذه الصفحة.', 'danger')
        return redirect(url_for('main.dashboard'))
    return decorated

@admin_bp.route('/')
@admin_required
def index():
    total_users = User.query.count()
    new_users = User.query.filter(User.created_at >= datetime.utcnow() - timedelta(days=7)).count()
    
    total_transactions = Transaction.query.count()
    today = datetime.utcnow().date()
    today_transactions = Transaction.query.filter(func.date(Transaction.created_at) == today).count()
    today_amount = db.session.query(func.sum(Transaction.amount)).filter(func.date(Transaction.created_at) == today).scalar() or 0
    recent_transactions = Transaction.query.order_by(Transaction.created_at.desc()).limit(10).all()
    
    total_wallets = Wallet.query.count()
    pending_payouts = PayoutLog.query.filter_by(status='pending').count()
    failed_payouts = PayoutLog.query.filter_by(status='failed').count()
    success_payouts = PayoutLog.query.filter_by(status='success').count()
    
    stats = {
        'users': total_users,
        'new_users': new_users,
        'transactions': total_transactions,
        'today_transactions': today_transactions,
        'today_amount': today_amount,
        'wallets': total_wallets,
        'pending_payouts': pending_payouts,
        'failed_payouts': failed_payouts,
        'success_payouts': success_payouts,
        'recent_transactions': recent_transactions
    }
    
    return render_template('admin.html', stats=stats)

@admin_bp.route('/payouts')
@admin_required
def payouts():
    status = request.args.get('status', '')
    query = PayoutLog.query.order_by(PayoutLog.created_at.desc())
    if status:
        query = query.filter_by(status=status)
    payouts = query.all()
    return render_template('admin_payouts.html', payouts=payouts, status_filter=status)
