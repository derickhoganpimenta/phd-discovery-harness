class CreateClassSessions < ActiveRecord::Migration[8.1]
  def change
    create_table :class_sessions do |t|
      t.string :title, null: false
      t.text :description
      t.datetime :starts_at, null: false
      t.datetime :ends_at, null: false
      t.integer :capacity, null: false
      t.integer :status, null: false, default: 0
      t.text :cancellation_reason
      t.datetime :cancelled_at

      t.timestamps
    end
  end
end
