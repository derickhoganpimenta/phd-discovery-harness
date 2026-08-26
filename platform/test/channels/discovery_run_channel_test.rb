# frozen_string_literal: true

require "test_helper"

class DiscoveryRunChannelTest < ActionCable::Channel::TestCase
  tests DiscoveryRunChannel

  setup do
    @run = discovery_runs(:one)
    stub_connection(current_user: users(:one))
  end

  test "subscribes for owner" do
    subscribe run_id: @run.id

    assert subscription.confirmed?
    assert_has_stream "discovery_run_#{@run.id}"
  end

  test "rejects non-owner" do
    stub_connection(current_user: users(:other))
    subscribe run_id: @run.id

    assert subscription.rejected?
  end

  test "rejects unknown run" do
    subscribe run_id: 0

    assert subscription.rejected?
  end
end
