# frozen_string_literal: true

class OptionalTargetAuthAndLoginUrl < ActiveRecord::Migration[8.1]
  def change
    change_column_null :target_systems, :target_login_email, true
    change_column_null :target_systems, :target_login_password, true
    add_column :target_systems, :target_login_url, :string
  end
end
