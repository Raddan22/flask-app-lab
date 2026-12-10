"""Social network expansion."""
from alembic import op
import sqlalchemy as sa
revision = 'lab10_social'
down_revision = 'd1c9e7454762'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('users', sa.Column('role',sa.String(20),nullable=False,server_default='user'))
    op.add_column('posts',sa.Column('image',sa.String(255)))
    with op.batch_alter_table('comments') as b:
        b.add_column(sa.Column('user_id',sa.Integer(),nullable=True))
        b.create_foreign_key('fk_comments_user_id_users','users',['user_id'],['id'])
    op.create_table('likes',sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id'),primary_key=True),sa.Column('post_id',sa.Integer(),sa.ForeignKey('posts.id'),primary_key=True))
    op.create_table('follows',sa.Column('follower_id',sa.Integer(),sa.ForeignKey('users.id'),primary_key=True),sa.Column('followed_id',sa.Integer(),sa.ForeignKey('users.id'),primary_key=True))
    tags=sa.table('tags',sa.column('name',sa.String))
    conn=op.get_bind()
    for name in ['Технології','Навчання','Програмування','Ігри','Музика','Подорожі','Новини','Життя','Спорт','Ідеї']:
        if not conn.execute(sa.select(tags.c.name).where(tags.c.name==name)).first(): conn.execute(tags.insert().values(name=name))

def downgrade():
    op.drop_table('follows'); op.drop_table('likes')
    with op.batch_alter_table('comments') as b:
        b.drop_constraint('fk_comments_user_id_users',type_='foreignkey'); b.drop_column('user_id')
    with op.batch_alter_table('posts') as b: b.drop_column('image')
    with op.batch_alter_table('users') as b: b.drop_column('role')
