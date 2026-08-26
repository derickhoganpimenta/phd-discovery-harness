# frozen_string_literal: true

class DiscoveryRun < ApplicationRecord
  belongs_to :target_system
  has_many :discovery_run_logs, dependent: :destroy
  has_many :observations, dependent: :destroy
  has_one :operational_model, dependent: :destroy
  has_one :generated_api, dependent: :destroy
  has_one :discovery_access_report, dependent: :destroy
  has_one :evaluation_report, dependent: :destroy

  enum :status, { pending: 0, running: 1, completed: 2, failed: 3, blocked: 4 }
  enum :failure_category, {
    access_blocked: 0,
    auth_failed: 1,
    timeout: 2,
    internal: 3
  }, prefix: true

  validates :exploration_level, inclusion: { in: 1..5 }

  scope :active, -> { where(status: [ :pending, :running ]) }

  def mark_running!
    update!(status: :running, started_at: Time.current)
    target_system.discovering!
  end

  def mark_completed!
    update!(status: :completed, finished_at: Time.current)
    target_system.ready!
  end

  def mark_failed!(category:, message:)
    update!(status: :failed, failure_category: category, error_message: message, finished_at: Time.current)
    target_system.failed!
  end

  def mark_blocked!(category: :access_blocked, message:)
    update!(status: :blocked, failure_category: category, error_message: message, finished_at: Time.current)
    target_system.blocked!
  end
end
