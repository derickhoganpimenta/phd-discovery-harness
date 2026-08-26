# frozen_string_literal: true

require "test_helper"

class DnsVerifierTest < ActiveSupport::TestCase
  test "verify! updates target when txt record matches" do
    target = target_systems(:custom)
    txt_record = Resolv::DNS::Resource::IN::TXT.new("phd-verify=#{target.dns_verification_token}")

    fake_dns = Class.new do
      define_method(:getresources) { |*_args| [ txt_record ] }
    end.new

    Resolv::DNS.stub(:open, ->(*, &block) { block.call(fake_dns) }) do
      assert DnsVerifier.verify!(target)
      assert target.reload.dns_verified_at.present?
    end
  end

  test "verify! returns false when txt record missing" do
    target = target_systems(:custom)

    fake_dns = Class.new do
      define_method(:getresources) { |*_args| [] }
    end.new

    Resolv::DNS.stub(:open, ->(*, &block) { block.call(fake_dns) }) do
      assert_not DnsVerifier.verify!(target)
      assert_nil target.reload.dns_verified_at
    end
  end

  test "verify! requires custom host" do
    target = target_systems(:one)
    assert_raises(ArgumentError) { DnsVerifier.verify!(target) }
  end
end
