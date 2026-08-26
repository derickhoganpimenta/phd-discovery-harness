# frozen_string_literal: true

require "test_helper"

class PostmanCollectionBuilderTest < ActiveSupport::TestCase
  test "builds postman v2.1 collection from openapi with authentication folder" do
    openapi = {
      "info" => { "title" => "Pilot API" },
      "paths" => {
        "/pilot-app/v1/members" => {
          "get" => {
            "summary" => "member.list",
            "parameters" => [
              { "name" => "q", "in" => "query", "required" => false }
            ]
          }
        }
      }
    }

    collection = PostmanCollectionBuilder.build(
      slug: "pilot-app",
      openapi: openapi,
      base_url: "http://api.localhost:8080",
      target_requires_login: true
    )

    assert_equal PostmanCollectionBuilder::SCHEMA, collection.dig("info", "schema")
    assert_equal "Authentication", collection.dig("item", 0, "name")
    assert_equal "Create session", collection.dig("item", 0, "item", 0, "name")
    assert_equal 2, collection["item"].size
    assert_equal "GET", collection.dig("item", 1, "request", "method")
    assert_equal "Bearer {{targetSessionToken}}", collection.dig("item", 1, "request", "header", 0, "value")
    assert collection["variable"].any? { |variable| variable["key"] == "targetSessionToken" }
  end
end
