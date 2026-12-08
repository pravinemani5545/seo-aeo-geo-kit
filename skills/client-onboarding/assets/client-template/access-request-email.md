Subject: Access needed to start your SEO and AI search work

Hi <name>,

To start, we need access to a few tools. Each takes about a minute, and none of them gives us
access to your billing.

1. Google Search Console: Settings > Users and permissions > Add user.
   Add both, with Full permission:
   - {{SERVICE_ACCOUNT_EMAIL}} (our reporting service account)
   - {{ACCESS_EMAIL}}
2. Google Analytics 4: Admin > Property access management > + > Add users.
   Add both as Viewer (untick "Notify new users by email" for the service account):
   - {{SERVICE_ACCOUNT_EMAIL}}
   - {{ACCESS_EMAIL}}
   Then send us the property ID (Admin > Property details).
3. Google Tag Manager: Admin > User management > + > Add users.
   Add {{ACCESS_EMAIL}} with Read access to the website's container.
4. Website: <Webflow site invite / WordPress Editor account / Shopify collaborator access>.
5. Cloudflare (only if your site uses it): Members > Invite {{ACCESS_EMAIL}} with the
   Administrator Read Only role. We'll always ask before changing anything there.

Reply once it's done and we'll send the baseline report within two weeks.

Thanks,
<your name>
{{AGENCY_NAME}}
