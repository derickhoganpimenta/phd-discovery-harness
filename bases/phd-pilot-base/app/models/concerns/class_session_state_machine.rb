module ClassSessionStateMachine
  extend ActiveSupport::Concern

  included do
    validate :cancellation_reason_present_when_cancelled
  end

  def cancel!(reason:, notify_members: false)
    raise ArgumentError, "Cancellation reason is required" if reason.blank?
    raise ActiveRecord::RecordInvalid, self unless scheduled?

    ClassCancellationService.call(
      class_session: self,
      cancellation_reason: reason,
      notify_members: notify_members
    )
  end

  def complete!
    raise ActiveRecord::RecordInvalid, self unless scheduled?

    update!(status: :completed)
  end

  private

  def cancellation_reason_present_when_cancelled
    return unless cancelled?

    errors.add(:cancellation_reason, "is required when class is cancelled") if cancellation_reason.blank?
  end
end
