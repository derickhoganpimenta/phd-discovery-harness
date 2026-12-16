class NotificationLog < ApplicationRecord
  belongs_to :member

  enum :status, { pending: 0, sent: 1, failed: 2 }

  validates :notification_type, presence: true
  validates :subject, presence: true
  validates :body, presence: true
  validates :status, presence: true
end
