class ClassSession < ApplicationRecord
  include ClassSessionStateMachine

  has_many :enrollments, dependent: :destroy

  enum :status, { scheduled: 0, cancelled: 1, completed: 2 }

  validates :title, presence: true
  validates :starts_at, presence: true
  validates :ends_at, presence: true
  validates :capacity, presence: true, numericality: { only_integer: true, greater_than: 0 }
  validates :status, presence: true
  validate :ends_at_after_starts_at

  scope :upcoming, -> { scheduled.where("starts_at >= ?", Time.current).order(:starts_at) }

  def active_enrollments_count
    enrollments.active.count
  end

  def at_capacity?
    active_enrollments_count >= capacity
  end

  def available_spots
    capacity - active_enrollments_count
  end

  private

  def ends_at_after_starts_at
    return if starts_at.blank? || ends_at.blank?

    errors.add(:ends_at, "must be after start time") if ends_at <= starts_at
  end
end
