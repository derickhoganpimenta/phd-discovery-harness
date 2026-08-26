# frozen_string_literal: true

require "test_helper"

class DiscoveryRunsControllerTest < ActionDispatch::IntegrationTest
  test "creates discovery run and publishes kafka message" do
    sign_in_as users(:one)
    target = target_systems(:one)

    KafkaProducer.stub(:request_discovery!, true) do
      assert_difference "DiscoveryRun.count", 1 do
        post target_system_discovery_runs_url(target_system_slug: target.slug),
             params: { exploration_level: 3 }
      end
    end

    run = DiscoveryRun.order(:id).last
    assert_equal 3, run.exploration_level
    assert_redirected_to target_system_url(target)
  end

  test "blocks duplicate active discovery runs" do
    sign_in_as users(:one)
    target = target_systems(:custom)

    assert_no_difference "DiscoveryRun.count" do
      post target_system_discovery_runs_url(target_system_slug: target.slug)
    end

    assert_redirected_to target_system_url(target)
    assert_equal "A discovery is already in progress.", flash[:alert]
  end

  test "denies non-owner" do
    sign_in_as users(:other)
    target = target_systems(:one)

    post target_system_discovery_runs_url(target_system_slug: target.slug)
    assert_redirected_to dashboard_url
  end
end
