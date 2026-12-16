class Member < ApplicationRecord
  belongs_to :user, optional: true
  has_many :memberships, dependent: :destroy
  has_many :enrollments, dependent: :destroy
  has_many :notification_logs, dependent: :destroy

  enum :status, { active: 0, inactive: 1 }

  validates :first_name, presence: true
  validates :last_name, presence: true
  validates :email, presence: true, uniqueness: { case_sensitive: false },
                    format: { with: URI::MailTo::EMAIL_REGEXP }
  validates :status, presence: true

  normalizes :email, with: ->(email) { email.strip.downcase }

  scope :search, ->(query) {
    return all if query.blank?

    term = "%#{query.strip.downcase}%"
    where("LOWER(first_name) LIKE :term OR LOWER(last_name) LIKE :term OR LOWER(email) LIKE :term", term: term)
  }

  def full_name
    "#{first_name} #{last_name}"
  end

  def current_membership
    memberships.where(status: [ :active, :suspended ]).order(starts_on: :desc).first
  end
end
