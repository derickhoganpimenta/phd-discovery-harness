# frozen_string_literal: true

require "test_helper"

class ApiAccessLogBufferTest < ActiveSupport::TestCase
  parallelize(workers: 1)

  setup do
    @slug = "api-access-buffer-#{SecureRandom.hex(4)}"
  end

  teardown do
    ApiAccessLogBuffer.clear!(@slug)
  end

  test "append and fetch logs with incremental ids" do
    first = ApiAccessLogBuffer.append(@slug, {
      "level" => "info",
      "event_type" => "api.request",
      "message" => "GET /pilot-app/v1/members → 200 (12ms)"
    })
    second = ApiAccessLogBuffer.append(@slug, {
      "level" => "warn",
      "event_type" => "api.request",
      "message" => "GET /pilot-app/v1/members → 401 (3ms)"
    })

    logs = ApiAccessLogBuffer.fetch(@slug)
    assert_equal 2, logs.size
    assert_equal first[:id], logs.first["id"]
    assert_equal second[:id], logs.last["id"]
  end

  test "fetch supports after_id cursor" do
    ApiAccessLogBuffer.append(@slug, { "level" => "info", "event_type" => "api.request", "message" => "one" })
    second = ApiAccessLogBuffer.append(@slug, { "level" => "info", "event_type" => "api.request", "message" => "two" })

    logs = ApiAccessLogBuffer.fetch(@slug, after_id: second[:id] - 1)
    assert_equal 1, logs.size
    assert_equal "two", logs.first["message"]
  end
end
