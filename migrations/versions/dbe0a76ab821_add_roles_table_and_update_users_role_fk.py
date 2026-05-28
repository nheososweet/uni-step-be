"""add_roles_table_and_update_users_role_fk

Revision ID: dbe0a76ab821
Revises: 4a9e20150b7e
Create Date: 2026-05-20 16:16:43.754800

"""
import uuid
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'dbe0a76ab821'
down_revision: Union[str, None] = '4a9e20150b7e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# UUIDs cố định cho default roles — đảm bảo idempotent khi rollback/re-run
ADMIN_ROLE_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
MEMBER_ROLE_ID = uuid.UUID("00000000-0000-0000-0000-000000000002")


def upgrade() -> None:
    # 1. Tạo bảng roles
    op.create_table(
        'roles',
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('key', sa.String(length=50), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_roles_key'), 'roles', ['key'], unique=True)

    # 2. Insert default roles với ID cố định (để data migration bên dưới dùng được)
    roles_table = sa.table('roles',
        sa.column('id', sa.UUID()),
        sa.column('name', sa.String()),
        sa.column('key', sa.String()),
        sa.column('description', sa.String()),
        sa.column('is_active', sa.Boolean()),
    )
    op.bulk_insert(roles_table, [
        {"id": ADMIN_ROLE_ID, "name": "Administrator", "key": "admin", "description": "Toan quyen he thong", "is_active": True},
        {"id": MEMBER_ROLE_ID, "name": "Member", "key": "member", "description": "Thanh vien thuong", "is_active": True},
    ])

    # 3. Thêm cột role_id nullable trước (để update data cũ)
    op.add_column('users', sa.Column('role_id', sa.UUID(), nullable=True))

    # 4. Data migration: map giá trị enum cũ sang role_id
    op.execute(
        sa.text("UPDATE users SET role_id = :admin_id WHERE role = 'ADMIN'").bindparams(
            admin_id=ADMIN_ROLE_ID
        )
    )
    op.execute(
        sa.text("UPDATE users SET role_id = :member_id WHERE role = 'USER'").bindparams(
            member_id=MEMBER_ROLE_ID
        )
    )
    # Users chưa có role (edge case) → gán member
    op.execute(
        sa.text("UPDATE users SET role_id = :member_id WHERE role_id IS NULL").bindparams(
            member_id=MEMBER_ROLE_ID
        )
    )

    # 5. Thêm FK constraint và NOT NULL
    op.create_foreign_key('fk_users_role_id', 'users', 'roles', ['role_id'], ['id'], ondelete='RESTRICT')
    op.alter_column('users', 'role_id', nullable=False)

    # 6. Xoá cột role cũ
    op.drop_column('users', 'role')

    # 7. Xoá enum type không còn dùng
    op.execute("DROP TYPE IF EXISTS userrole")


def downgrade() -> None:
    # Tạo lại enum type
    userrole_enum = postgresql.ENUM('USER', 'ADMIN', name='userrole')
    userrole_enum.create(op.get_bind(), checkfirst=True)

    # Thêm lại cột role
    op.add_column('users', sa.Column('role', postgresql.ENUM('USER', 'ADMIN', name='userrole'), nullable=True))

    # Reverse data migration
    op.execute(
        sa.text("UPDATE users SET role = 'ADMIN' WHERE role_id = :admin_id").bindparams(
            admin_id=ADMIN_ROLE_ID
        )
    )
    op.execute(
        sa.text("UPDATE users SET role = 'USER' WHERE role_id != :admin_id").bindparams(
            admin_id=ADMIN_ROLE_ID
        )
    )
    op.alter_column('users', 'role', nullable=False)

    # Xoá role_id
    op.drop_constraint('fk_users_role_id', 'users', type_='foreignkey')
    op.drop_column('users', 'role_id')

    # Xoá bảng roles
    op.drop_index(op.f('ix_roles_key'), table_name='roles')
    op.drop_table('roles')
