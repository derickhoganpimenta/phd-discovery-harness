class User < ApplicationRecord
  has_secure_password
  has_one :member, dependent: :nullify

  enum :role, { admin: 0, operator: 1, member: 2 }

  validates :name, presence: true
  validates :email, presence: true, uniqueness: { case_sensitive: false },
                    format: { with: URI::MailTo::EMAIL_REGEXP }
  validates :role, presence: true

  normalizes :email, with: ->(email) { email.strip.downcase }

  def staff?
    admin? || operator?
  end
end
