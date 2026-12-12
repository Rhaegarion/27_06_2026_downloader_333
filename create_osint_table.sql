/* ============================================================================
   INTEL-X OSINT profiles table (Microsoft SQL Server)
   Run once in SQL Server Management Studio (SSMS), in the same database
   as MessageDetails. Every station should use exactly these names.

   One ROW PER PHONE NUMBER. If a person has two numbers, add two rows with
   the same Person_Ref; INTEL-X groups them by Person_Ref.
   Phone_no can be typed in any format (+91 98765 43210, 09876543210, ...):
   Phone_Key is computed automatically from the last 10 digits and is what
   INTEL-X matches on.
   ========================================================================== */

IF OBJECT_ID('dbo.OsintProfiles', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.OsintProfiles (
        OsintId        INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        Person_Ref     NVARCHAR(50)   NULL,      -- same value for all numbers of one person
        Target_Name    NVARCHAR(200)  NOT NULL,
        Phone_no       NVARCHAR(30)   NOT NULL,
        Email_id       NVARCHAR(200)  NULL,
        Country        NVARCHAR(100)  NULL,
        Address        NVARCHAR(1000) NULL,
        Date_Of_Birth  DATE           NULL,
        Other_photo    NVARCHAR(500)  NULL,      -- full path to photo, e.g. D:\osint_photos\ABC123.jpg
        Remarks        NVARCHAR(MAX)  NULL,
        Created_On     DATETIME2(0)   NOT NULL CONSTRAINT DF_OsintProfiles_Created DEFAULT SYSDATETIME(),
        Updated_On     DATETIME2(0)   NULL,
        Phone_Key AS CAST(RIGHT(
            REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(Phone_no, '+', ''), ' ', ''), '-', ''),
                    '(', ''), ')', ''), '.', ''), 10) AS NVARCHAR(10)) PERSISTED
    );

    CREATE INDEX IX_OsintProfiles_PhoneKey  ON dbo.OsintProfiles (Phone_Key);
    CREATE INDEX IX_OsintProfiles_PersonRef ON dbo.OsintProfiles (Person_Ref);
END
GO

/* Example rows (delete before real use) */
-- INSERT INTO dbo.OsintProfiles (Person_Ref, Target_Name, Phone_no, Country, Other_photo)
-- VALUES (N'P0001', N'Test Person', N'+91 98765 43210', N'India', N'D:\osint_photos\P0001.jpg'),
--        (N'P0001', N'Test Person', N'00971501234567',  N'UAE',   N'D:\osint_photos\P0001.jpg');

/* How INTEL-X looks a number up (any format in, last 10 digits compared) */
-- SELECT * FROM dbo.OsintProfiles WHERE Phone_Key = RIGHT('919876543210', 10);
