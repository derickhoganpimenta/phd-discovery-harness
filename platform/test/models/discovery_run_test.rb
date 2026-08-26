# frozen_string_literal: true

require "test_helper"

class DiscoveryRunTest < ActiveSupport::TestCase
  test "mark_running! updates run and target status" do
    run = discovery_runs(:pending)
    run.mark_running!

    assert run.running?
    assert run.started_at.present?
    assert run.target_system.discovering?
  end

  test "mark_completed! updates run and target status" do
    run = discovery_runs(:running)
    run.mark_completed!

    assert run.completed?
    assert run.finished_at.present?
    assert run.target_system.ready?
  end

  test "mark_failed! records failure details" do
    run = discovery_runs(:running)
    run.mark_failed!(category: :timeout, message: "Timed out")

    assert run.failed?
    assert_equal "timeout", run.failure_category
    assert_equal "Timed out", run.error_message
    assert run.target_system.failed?
  end

  test "mark_blocked! records blocked state" do
    run = discovery_runs(:running)
    run.mark_blocked!(message: "CAPTCHA detected")

    assert run.blocked?
    assert_equal "CAPTCHA detected", run.error_message
    assert run.target_system.blocked?
  end

  test "active scope includes pending and running runs" do
    assert_includes DiscoveryRun.active, discovery_runs(:pending)
    assert_includes DiscoveryRun.active, discovery_runs(:running)
    assert_not_includes DiscoveryRun.active, discovery_runs(:one)
  end

  test "validates exploration level range" do
    run = DiscoveryRun.new(
      target_system: target_systems(:one),
      exploration_level: 6
    )
    assert_not run.valid?
  end
end
