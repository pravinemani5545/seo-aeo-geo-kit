Subject: Access needed to start your SEO and AI search work

Hi <name>,

To start, we need access to a few tools. Each takes about a minute. We ask for read access
wherever reading is enough, and we never change anything without asking you first.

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
6. Google Business Profile (only if you serve customers at a place or in an area): in the
   profile's settings, People and access > Add, invite {{ACCESS_EMAIL}} as Manager.
7. One check, no access needed: in Search Console, confirm that your site is included in
   "Search generative AI features". It decides whether Google's AI answers can link to you.
   Google's page on it: https://support.google.com/webmasters/answer/16984139
8. Tell us which review sites you have a profile on (Google, Yelp, Trustpilot, G2, Capterra or
   others). We don't need a login to start.

Reply once it's done and we'll send the baseline report within two weeks.

Thanks,
{{SENDER_NAME}}
{{AGENCY_NAME}}
