class CreateEnrollments < ActiveRecord::Migration[8.1]
  def change
    create_table :enrollments do |t|
      t.references :member, null: false, foreign_key: true
      t.references :class_session, null: false, foreign_key: true
      t.integer :status, null: false, default: 0
      t.datetime :enrolled_at, null: false
      t.datetime :cancelled_at

      t.timestamps
    end

    add_index :enrollments, [ :member_id, :class_session_id ],
              unique: true,
              where: "status = 0",
              name: "index_enrollments_on_member_and_class_session_active"
  end
end
