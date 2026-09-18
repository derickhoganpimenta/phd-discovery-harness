# frozen_string_literal: true

require "test_helper"

class ApiAccessEventConsumerTest < ActiveSupport::TestCase
  setup do
    @broadcasts = []
    ApiAccessLogBuffer.clear!("pilot-app")
  end

  teardown do
    ApiAccessLogBuffer.clear!("pilot-app")
  end

  test "handle_message stores and broadcasts api access logs" do
    ApiAccessEventBroadcaster.stub(:broadcast_log, ->(slug, log) {
      @broadcasts << { slug: slug, log: log }
    }) do
      ApiAccessEventConsumer.handle_message(
        {
          "target_system_slug" => "pilot-app",
          "event" => "log",
          "log" => {
            "level" => "info",
            "event_type" => "api.request",
            "message" => "GET /pilot-app/v1/members → 200 (10ms)",
            "http_status" => 200
          }
        }
      )
    end

    assert_equal 1, @broadcasts.size
    assert_equal "pilot-app", @broadcasts.first[:slug]
    assert_equal 200, @broadcasts.first[:log][:http_status]
    assert_equal 1, ApiAccessLogBuffer.fetch("pilot-app").size
  end

  test "start is a no-op during asset precompile" do
    previous = ENV["SECRET_KEY_BASE_DUMMY"]
    ENV["SECRET_KEY_BASE_DUMMY"] = "1"
    begin
      ApiAccessEventConsumer.instance_variable_set(:@thread, nil)
      ApiAccessEventConsumer.start
      assert_nil ApiAccessEventConsumer.instance_variable_get(:@thread)
    ensure
      if previous
        ENV["SECRET_KEY_BASE_DUMMY"] = previous
      else
        ENV.delete("SECRET_KEY_BASE_DUMMY")
      end
    end
  end
end
