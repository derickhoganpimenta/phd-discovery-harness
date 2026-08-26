# frozen_string_literal: true

class DnsVerifier
  def self.verify!(target_system)
    raise ArgumentError, "Custom host required" unless target_system.custom_api_host.present?

    txt_name = "_phd-verify.#{target_system.custom_api_host}"
    expected = "phd-verify=#{target_system.dns_verification_token}"

    verified = Resolv::DNS.open do |dns|
      records = dns.getresources(txt_name, Resolv::DNS::Resource::IN::TXT)
      records.any? { |r| r.strings.join.include?(expected) }
    end

    target_system.update!(dns_verified_at: Time.current) if verified
    verified
  rescue Resolv::ResolvError
    false
  end
end
