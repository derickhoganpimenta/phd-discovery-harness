class Enrollment < ApplicationRecord
  belongs_to :member
  belongs_to :class_session

  enum :status, { active: 0, cancelled: 1 }

  validates :enrolled_at, presence: true
  validates :status, presence: true
  validate :member_not_already_enrolled
  validate :class_session_not_cancelled
  validate :class_session_not_at_capacity, on: :create

  def cancel!
    return false unless active?

    update!(status: :cancelled, cancelled_at: Time.current)
  end

  private

  def member_not_already_enrolled
    return unless member_id && class_session_id

    existing = Enrollment.active.where(member_id: member_id, class_session_id: class_session_id)
    existing = existing.where.not(id: id) if persisted?

    errors.add(:member, "already has an active enrollment for this class") if existing.exists?
  end

  def class_session_not_cancelled
    return unless active?
    return unless class_session&.cancelled?

    errors.add(:class_session, "is cancelled and cannot accept enrollments")
  end

  def class_session_not_at_capacity
    return unless active?
    return unless class_session&.at_capacity?

    errors.add(:class_session, "has reached capacity")
  end
end
