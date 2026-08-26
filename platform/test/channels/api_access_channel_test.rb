# frozen_string_literal: true

require "test_helper"

class ApiAccessChannelTest < ActionCable::Channel::TestCase
  tests ApiAccessChannel

  setup do
    @target = target_systems(:one)
    stub_connection(current_user: users(:one))
  end

  test "subscribes for owner" do
    subscribe slug: @target.slug

    assert subscription.confirmed?
    assert_has_stream "api_access_#{@target.slug}"
  end

  test "rejects non-owner" do
    stub_connection(current_user: users(:other))
    subscribe slug: @target.slug

    assert subscription.rejected?
  end
end
