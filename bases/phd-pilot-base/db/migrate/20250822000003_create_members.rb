class CreateMembers < ActiveRecord::Migration[8.1]
  def change
    create_table :members do |t|
      t.string :first_name, null: false
      t.string :last_name, null: false
      t.string :email, null: false
      t.string :phone
      t.integer :status, null: false, default: 0
      t.references :user, null: true, foreign_key: true, index: { unique: true, where: "user_id IS NOT NULL" }

      t.timestamps
    end

    add_index :members, :email, unique: true
  end
end
