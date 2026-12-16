class ClassCancellationService
  def self.call(class_session:, cancellation_reason:, notify_members: false)
    new(class_session:, cancellation_reason:, notify_members:).call
  end

  def initialize(class_session:, cancellation_reason:, notify_members: false)
    @class_session = class_session
    @cancellation_reason = cancellation_reason
    @notify_members = notify_members
  end

  def call
    ActiveRecord::Base.transaction do
      @class_session.update!(
        status: :cancelled,
        cancellation_reason: @cancellation_reason,
        cancelled_at: Time.current
      )

      create_notification_logs if @notify_members
    end

    @class_session
  end

  private

  def create_notification_logs
    @class_session.enrollments.active.includes(:member).find_each do |enrollment|
      NotificationLog.create!(
        member: enrollment.member,
        notification_type: "class_cancellation",
        subject: "Class Cancelled: #{@class_session.title}",
        body: "The class \"#{@class_session.title}\" scheduled for #{@class_session.starts_at.to_fs(:long)} has been cancelled. Reason: #{@cancellation_reason}",
        status: :sent,
        metadata: {
          class_session_id: @class_session.id,
          enrollment_id: enrollment.id,
          cancellation_reason: @cancellation_reason
        }
      )
    end
  end
end
