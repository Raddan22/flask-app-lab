import os, uuid, smtplib
from email.message import EmailMessage
from pathlib import Path
from flask import Blueprint, abort, render_template, request, redirect, url_for, current_app, flash
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import TextAreaField
from wtforms.validators import Length, DataRequired
from markupsafe import Markup
from PIL import Image
import bleach, markdown
from app import db
from app.models import User, Profile, Post, Comment, Like, Follow
social_bp = Blueprint('social', __name__, url_prefix='/social')

def can_edit(owner):
    return current_user.is_authenticated and (current_user.id == owner or current_user.role == 'admin')

def visible_post(id):
    post = db.get_or_404(Post, id)
    if not post.is_active and not can_edit(post.user_id): abort(404)
    return post

def save_image(file):
    if not file or not file.filename: return None
    name = 'uploads/' + uuid.uuid4().hex + '.jpg'
    target = Path(current_app.static_folder) / name
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with Image.open(file.stream) as im:
            if im.width * im.height > 25000000: abort(400)
            im.thumbnail((1600,1600))
            im.convert('RGB').save(target, 'JPEG')
    except (OSError, ValueError): abort(400, 'Invalid image')
    return name

def format_text(value):
    return Markup(bleach.clean(markdown.markdown(value), tags=['p','br','strong','em','h1','h2','h3','ul','ol','li','blockquote','code','pre'], strip=True))

def notify(user, subject):
    if not user or not os.getenv('SMTP_HOST'): return
    try:
        msg = EmailMessage(); msg['From'] = os.environ['SMTP_FROM']; msg['To'] = user.email; msg['Subject'] = subject; msg.set_content(subject)
        with smtplib.SMTP(os.environ['SMTP_HOST'], int(os.getenv('SMTP_PORT','587')), timeout=5) as smtp:
            smtp.starttls(); smtp.login(os.environ['SMTP_USER'], os.environ['SMTP_PASSWORD']); smtp.send_message(msg)
    except Exception: current_app.logger.exception('Email delivery failed')

class ProfileForm(FlaskForm):
    bio = TextAreaField('Про себе', validators=[Length(max=255)])
    avatar = FileField('Аватар', validators=[FileAllowed(['jpg','jpeg','png','webp'])])
class CommentForm(FlaskForm):
    content = TextAreaField('Коментар', validators=[DataRequired(), Length(max=2000)])

@social_bp.get('/profile/<int:id>')
def profile(id):
    user = db.get_or_404(User,id)
    page = db.paginate(db.select(Post).where(Post.user_id==id, Post.is_active==True).order_by(Post.publish_date.desc()), per_page=9)
    following = current_user.is_authenticated and db.session.get(Follow,(current_user.id,id)) is not None
    return render_template('social/profile.html', user=user, page=page, following=following, followers=Follow.query.filter_by(followed_id=id).count(), follows=Follow.query.filter_by(follower_id=id).count())

@social_bp.route('/profile/edit', methods=['GET','POST'])
@login_required
def edit_profile():
    form = ProfileForm(obj=current_user.profile)
    if form.validate_on_submit():
        profile = current_user.profile or Profile(user=current_user)
        profile.bio = form.bio.data
        if form.avatar.data: profile.avatar = save_image(form.avatar.data)
        db.session.add(profile); db.session.commit()
        return redirect(url_for('social.profile',id=current_user.id))
    return render_template('social/form.html',form=form,title='Редагувати профіль')

@social_bp.post('/follow/<int:id>')
@login_required
def follow(id):
    user=db.get_or_404(User,id)
    if id==current_user.id: abort(400)
    row=db.session.get(Follow,(current_user.id,id))
    if row: db.session.delete(row)
    else: db.session.add(Follow(follower_id=current_user.id,followed_id=id))
    db.session.commit()
    if not row: notify(user,'Новий підписник')
    return redirect(url_for('social.profile',id=id))

@social_bp.get('/feed')
@login_required
def feed():
    ids=db.select(Follow.followed_id).where(Follow.follower_id==current_user.id)
    page=db.paginate(db.select(Post).where(Post.is_active==True, (Post.user_id.in_(ids) | (Post.user_id==current_user.id))).order_by(Post.publish_date.desc()),per_page=9)
    return render_template('posts.html',posts=page.items,page=page,q='',feed=True)

@social_bp.post('/like/<int:id>')
@login_required
def like(id):
    post=visible_post(id); row=db.session.get(Like,(current_user.id,id))
    if row: db.session.delete(row)
    else: db.session.add(Like(user_id=current_user.id,post_id=id))
    db.session.commit()
    return redirect(url_for('posts.detail_post',id=id))

@social_bp.post('/comment/<int:id>')
@login_required
def comment(id):
    post=visible_post(id); form=CommentForm()
    if form.validate_on_submit():
        db.session.add(Comment(content=form.content.data,post_id=id,user_id=current_user.id)); db.session.commit(); notify(post.user,'Новий коментар')
    else: flash('Некоректний коментар','danger')
    return redirect(url_for('posts.detail_post',id=id))

@social_bp.route('/comment/<int:id>/edit',methods=['GET','POST'])
@login_required
def edit_comment(id):
    row=db.get_or_404(Comment,id)
    if not can_edit(row.user_id): abort(403)
    form=CommentForm(obj=row)
    if form.validate_on_submit():
        row.content=form.content.data; db.session.commit(); return redirect(url_for('posts.detail_post',id=row.post_id))
    return render_template('social/form.html',form=form,title='Редагувати коментар')

@social_bp.post('/comment/<int:id>/delete')
@login_required
def delete_comment(id):
    row=db.get_or_404(Comment,id)
    if not can_edit(row.user_id): abort(403)
    pid=row.post_id; db.session.delete(row); db.session.commit(); return redirect(url_for('posts.detail_post',id=pid))

@social_bp.get('/admin')
@login_required
def admin():
    if current_user.role!='admin': abort(403)
    return render_template('social/admin.html',users=User.query.all(),posts=Post.query.all(),comments=Comment.query.all())

@social_bp.post('/admin/user/<int:id>/delete')
@login_required
def delete_user(id):
    if current_user.role!='admin' or id==current_user.id: abort(403)
    user=db.get_or_404(User,id)
    Follow.query.filter((Follow.follower_id==id)|(Follow.followed_id==id)).delete(synchronize_session=False)
    Like.query.filter_by(user_id=id).delete(); Comment.query.filter_by(user_id=id).delete(); db.session.delete(user); db.session.commit()
    return redirect(url_for('social.admin'))
