class CreateMemberships < ActiveRecord::Migration[8.1]
  def change
    create_table :memberships do |t|
      t.references :member, null: false, foreign_key: true
      t.references :membership_plan, null: false, foreign_key: true
      t.integer :status, null: false, default: 0
      t.date :starts_on, null: false
      t.date :ends_on
      t.text :suspension_reason
      t.datetime :suspended_at

      t.timestamps
    end
  end
end
