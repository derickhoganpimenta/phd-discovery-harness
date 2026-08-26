# frozen_string_literal: true

class User < ApplicationRecord
  has_secure_password

  enum :role, { user: 0, admin: 1 }

  has_many :target_systems, foreign_key: :owner_id, dependent: :restrict_with_error, inverse_of: :owner
  has_many :api_keys, dependent: :destroy

  validates :email, presence: true, uniqueness: true, format: { with: URI::MailTo::EMAIL_REGEXP }
  validates :name, presence: true
  validates :password, length: { minimum: 8 }, confirmation: true, if: -> { password.present? }
end
