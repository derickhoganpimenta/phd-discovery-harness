module MembershipStateMachine
  extend ActiveSupport::Concern

  included do
    validate :suspension_reason_present_when_suspended
  end

  def suspend!(reason:)
    raise ArgumentError, "Suspension reason is required" if reason.blank?
    raise ActiveRecord::RecordInvalid, self unless active?

    update!(
      status: :suspended,
      suspension_reason: reason,
      suspended_at: Time.current
    )
  end

  def reactivate!
    raise ActiveRecord::RecordInvalid, self unless suspended?

    update!(
      status: :active,
      suspension_reason: nil,
      suspended_at: nil
    )
  end

  def cancel!
    raise ActiveRecord::RecordInvalid, self unless active? || suspended?

    update!(status: :cancelled)
  end

  private

  def suspension_reason_present_when_suspended
    return unless suspended?

    errors.add(:suspension_reason, "is required when membership is suspended") if suspension_reason.blank?
  end
end
